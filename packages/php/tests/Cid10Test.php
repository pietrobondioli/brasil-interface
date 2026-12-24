<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Cid10;
use BrasilInterface\Cid10Info;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class Cid10Test extends TestCase
{
    public function testIsValidAcceptsASubcategoryWithOrWithoutTheDotInAnyCase(): void
    {
        self::assertTrue(Cid10::isValid('A00.0'));
        self::assertTrue(Cid10::isValid('A000'));
        self::assertTrue(Cid10::isValid(' a00.0 '));
        self::assertTrue(Cid10::isValid('U80.1'));
    }

    public function testIsValidAcceptsACategoryWithNoSubdivisionOnly(): void
    {
        self::assertTrue(Cid10::isValid('A09'));
        self::assertTrue(Cid10::isValid('B99'));
        self::assertFalse(Cid10::isValid('A00'));
        self::assertFalse(Cid10::isValid('U80'));
    }

    /** @return iterable<string, array{string}> */
    public static function notInTheList(): iterable
    {
        yield 'a dot in the wrong place' => ['A.00'];
        yield 'five characters' => ['A0000'];
        yield 'a leading digit' => ['1A00'];
        yield 'a letter O for a zero' => ['A0O.0'];
        yield 'a fullwidth letter' => ['Ａ00.0'];
        yield 'empty' => [''];
        yield 'over the cap' => ['A' . str_repeat('0', 256)];
    }

    #[DataProvider('notInTheList')]
    public function testIsValidIsFalseForACodeNotInTheListOrOfTheWrongShape(string $value): void
    {
        self::assertFalse(Cid10::isValid($value));
    }

    public function testFormatGivesAaaDForFourCharactersAndAaaForThree(): void
    {
        self::assertSame('A00.0', Cid10::format('A00.0'));
        self::assertSame('A00.0', Cid10::format('a000'));
        self::assertSame('A09', Cid10::format('A.09'));
        self::assertSame('A00', Cid10::format('A00'));
    }

    public function testParseGivesTheCanonicalFormWithNoDot(): void
    {
        self::assertSame('A000', Cid10::parse('A00.0'));
        self::assertSame('U801', Cid10::parse(' U80.1 '));
        self::assertSame('A09', Cid10::parse('a09'));
        self::assertSame('A00', Cid10::parse('A00'));
    }

    /** @return iterable<string, array{string, string}> */
    public static function wrongShapes(): iterable
    {
        yield 'five characters' => ['A0000', 'cid10.R1'];
        yield 'a letter O' => ['A0O.0', 'cid10.R1'];
        yield 'a mark' => ['A!00', 'cid10.R2'];
        yield 'a fullwidth letter' => ['Ａ00', 'cid10.R2'];
        yield 'over the cap' => [str_repeat('A', 257), 'cid10.R1'];
    }

    #[DataProvider('wrongShapes')]
    public function testFormatAndParseRaiseInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        $this->expectInvalidInput('cid10.format', $rule, fn() => Cid10::format($value));
        $this->expectInvalidInput('cid10.parse', $rule, fn() => Cid10::parse($value));
    }

    /** @param \Closure(): mixed $call */
    private function expectInvalidInput(string $fn, string $rule, \Closure $call): void
    {
        try {
            $call();
            self::fail("{$fn} must raise");
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame($fn, $e->function);
            self::assertSame($rule, $e->rule);
        }
    }

    public function testGetReturnsTheRecordWithEmptyFlagsAsNull(): void
    {
        self::assertEquals(
            new Cid10Info('A000', 'Cólera devida a Vibrio cholerae 01, biótipo cholerae', null, null, null),
            Cid10::get('A00.0'),
        );
        self::assertNotNull(Cid10::get('Z99.9'));
    }

    public function testGetFoldsTheLetterToUpperCase(): void
    {
        self::assertEquals(Cid10::get('A00.0'), Cid10::get('a00.0'));
    }

    public function testGetReturnsTheFlagsTheSourceGives(): void
    {
        self::assertEquals(['*', null, null], self::flags(Cid10::get('D630')));
        self::assertEquals(['+', null, null], self::flags(Cid10::get('A065')));
        self::assertEquals([null, 'F', null], self::flags(Cid10::get('A34')));
        self::assertEquals(['+', 'M', null], self::flags(Cid10::get('B260')));
        self::assertEquals([null, null, 'N'], self::flags(Cid10::get('A311')));
    }

    /** @return array{?string, ?string, ?string} */
    private static function flags(?Cid10Info $record): array
    {
        self::assertNotNull($record);

        return [$record->classif, $record->restrSexo, $record->causaObito];
    }

    /** @return iterable<string, array{string}> */
    public static function absentOrMalformedKeys(): iterable
    {
        yield 'absent' => ['A00'];
        yield 'empty' => [''];
        yield 'a leading digit' => ['1A00'];
    }

    #[DataProvider('absentOrMalformedKeys')]
    public function testGetReturnsNullForAnAbsentOrMalformedKey(string $value): void
    {
        self::assertNull(Cid10::get($value));
    }
}
