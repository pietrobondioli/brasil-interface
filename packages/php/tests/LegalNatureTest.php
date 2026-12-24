<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\LegalNature;
use BrasilInterface\LegalNatureInfo;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\Attributes\Group;
use PHPUnit\Framework\TestCase;

final class LegalNatureTest extends TestCase
{
    public function testIsValidAcceptsACodeWithOrWithoutTheHyphenAndSpacesAtTheEndsAndInside(): void
    {
        self::assertTrue(LegalNature::isValid('206-2'));
        self::assertTrue(LegalNature::isValid('2062'));
        self::assertTrue(LegalNature::isValid(' 2 06-2 '));
        self::assertTrue(LegalNature::isValid("\u{A0}2062\u{3000}"));
    }

    public function testTheCapCountsCodePointsBeforeTheTrim(): void
    {
        self::assertTrue(LegalNature::isValid('2062' . str_repeat(' ', 252)));
        self::assertFalse(LegalNature::isValid(str_repeat(' ', 253) . '2062'));
    }

    /** @return iterable<string, array{string}> */
    public static function otherValues(): iterable
    {
        yield 'a code outside the table' => ['1000'];
        yield 'a letter' => ['2062x'];
        yield 'a dot' => ['206.2'];
        yield 'a missing digit' => ['206-'];
        yield 'five digits' => ['20622'];
        yield 'fullwidth digits' => ["\u{FF12}\u{FF10}\u{FF16}\u{FF12}"];
        yield 'a newline inside' => ["2\n062"];
        yield 'an underscore' => ['2_062'];
        yield 'an empty value' => [''];
    }

    #[DataProvider('otherValues')]
    public function testIsValidIsFalseForAValueOutsideTheTableOrOfAWrongShape(string $value): void
    {
        self::assertFalse(LegalNature::isValid($value));
        self::assertNull(LegalNature::get($value));
    }

    public function testIsValidIsFalseForAValueOverTheCap(): void
    {
        self::assertFalse(LegalNature::isValid(str_repeat('2062', 65)));
    }

    public function testGetGivesTheRecordAndTheCategoryOfACode(): void
    {
        self::assertEquals(
            new LegalNatureInfo('2062', 'Sociedade Empresária Limitada', '2'),
            LegalNature::get('2062'),
        );
        self::assertSame('1015', LegalNature::get('101-5')?->code);
    }

    public function testGetDescriptionIsNullOutsideTheTable(): void
    {
        self::assertNull(LegalNature::getDescription('206'));
        self::assertSame('Sociedade Empresária Limitada', LegalNature::getDescription('206-2'));
    }

    public function testFormatPrintsTheHyphenAndChecksOnlyTheShape(): void
    {
        self::assertSame('206-2', LegalNature::format('2062'));
        self::assertSame('100-0', LegalNature::format('1000'));
        $e = $this->raised(fn() => LegalNature::format('206.2'));
        self::assertSame(ErrorKind::InvalidInput, $e->kind);
        self::assertSame('legalNature.format', $e->function);
        self::assertSame('legalNature.R8', $e->rule);
        self::assertSame('legalNature.R8', $this->raised(fn() => LegalNature::format(str_repeat('2', 257)))->rule);
    }

    public function testParseGivesTheFourDigitsAndNamesR8ForAWrongShape(): void
    {
        self::assertSame('2062', LegalNature::parse('206-2'));
        $e = $this->raised(fn() => LegalNature::parse('20622'));
        self::assertSame('legalNature.parse', $e->function);
        self::assertSame('legalNature.R8', $e->rule);
    }

    /** Skip-coverage: 3000 draws run without the driver; testGenerateDrawsEachRowAndNoIndexPastTheLast is its covered form. */
    #[Group('skip-coverage')]
    public function testGenerateGivesOneCodeOfTheTableAndEveryCodeCanComeUp(): void
    {
        $drawn = [];
        for ($i = 0; $i < 3000; $i++) {
            $code = LegalNature::generate();
            self::assertMatchesRegularExpression('/\A[0-9]{4}\z/', $code);
            self::assertTrue(LegalNature::isValid($code));
            $drawn[$code] = true;
        }
        foreach (LegalNature::list() as $row) {
            self::assertArrayHasKey($row->code, $drawn);
        }
    }

    /** Each index of the table, scripted, gives that row's code; the index past the last row is refused by the draw. */
    public function testGenerateDrawsEachRowAndNoIndexPastTheLast(): void
    {
        $codes = array_map(static fn(LegalNatureInfo $row): string => $row->code, LegalNature::list());
        foreach (array_keys($codes) as $i) {
            RandomScript::use([$i]);
            self::assertSame($codes[$i], LegalNature::generate());
        }
        RandomScript::use([count($codes)]);
        $this->expectException(\LogicException::class);
        LegalNature::generate();
    }

    protected function tearDown(): void
    {
        RandomScript::reset();
    }

    public function testListGivesTheNinetyTwoRecordsInCodeOrder(): void
    {
        $codes = array_map(static fn(LegalNatureInfo $row): string => $row->code, LegalNature::list());
        self::assertCount(92, $codes);
        $sorted = $codes;
        sort($sorted, SORT_STRING);
        self::assertSame($sorted, $codes);
    }

    public function testListByCategoryGivesOneCategoryAndTrimsIt(): void
    {
        self::assertCount(32, LegalNature::listByCategory('1'));
        self::assertCount(6, LegalNature::listByCategory(' 4 '));
        self::assertCount(32, LegalNature::listByCategory(str_repeat(' ', 256) . '1'));
        foreach (LegalNature::listByCategory('5') as $row) {
            self::assertSame('5', $row->category);
        }
    }

    /** @return iterable<string, array{string}> */
    public static function badCategories(): iterable
    {
        yield 'zero' => ['0'];
        yield 'six' => ['6'];
        yield 'empty' => [''];
        yield 'two digits' => ['15'];
        yield 'a decimal' => ['1.0'];
        yield 'an arabic digit' => ["\u{0661}"];
    }

    #[DataProvider('badCategories')]
    public function testListByCategoryRejectsAnythingThatIsNotOneToFiveAsInvalidArgument(string $value): void
    {
        $e = $this->raised(fn() => LegalNature::listByCategory($value));
        self::assertSame(ErrorKind::InvalidArgument, $e->kind);
        self::assertSame('legalNature.listByCategory', $e->function);
        self::assertSame('legalNature.R10', $e->rule);
        self::assertSame('category', $e->field);
    }

    private function raised(\Closure $call): BrasilInterfaceException
    {
        try {
            $call();
        } catch (BrasilInterfaceException $e) {
            return $e;
        }
        self::fail('no BrasilInterfaceException was raised');
    }
}
