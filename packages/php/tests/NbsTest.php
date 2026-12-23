<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Nbs;
use BrasilInterface\NbsInfo;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class NbsTest extends TestCase
{
    public function testIsValidAcceptsTheCodesOfTheTableWithTheDotsWithoutThemAndWithSpaces(): void
    {
        self::assertTrue(Nbs::isValid('1.0101.11.00'));
        self::assertTrue(Nbs::isValid('101011100'));
        self::assertTrue(Nbs::isValid(" 1 0101.11.00\n"));
        self::assertTrue(Nbs::isValid('1.0101..11.00'));
    }

    /** @return iterable<string, array{string}> */
    public static function nonCodes(): iterable
    {
        yield 'a heading row' => ['1.0101.2'];
        yield 'a code outside the table' => ['1.0101.99.00'];
        yield 'a disputed code' => ['1.0402.11.10'];
        yield 'a disputed code, the other one' => ['1.0402.11.11'];
        yield 'a first digit that is not 1' => ['2.0101.11.00'];
        yield 'a wrong length' => ['1.0101.11'];
        yield 'a dash' => ['1-0101-11-00'];
        yield 'fullwidth digits' => ["\u{FF11}.0101.11.00"];
        yield 'an empty value' => [''];
    }

    #[DataProvider('nonCodes')]
    public function testIsValidRejectsAHeadingRowACodeOutsideTheTableAndAWrongShape(string $value): void
    {
        self::assertFalse(Nbs::isValid($value));
        self::assertNull(Nbs::get($value));
    }

    public function testIsValidGivesFalseForATooLongValue(): void
    {
        self::assertFalse(Nbs::isValid(str_repeat('1', 257)));
    }

    public function testGetReturnsTheCodeAndTheTitle(): void
    {
        self::assertEquals(
            new NbsInfo('101011100', 'Serviços de construção de edificações residenciais de um e dois pavimentos'),
            Nbs::get('1.0101.11.00'),
        );
        self::assertSame(
            'Serviços de instalação de maquinários, equipamentos, instrumentos e aparelhos médico-hospitalares, óticos e de precisão',
            Nbs::get('1.2003.24.00')?->title,
        );
    }

    public function testFormatMasksTheCodeAsNNNNNNNN(): void
    {
        self::assertSame('1.0101.11.00', Nbs::format('101011100'));
        self::assertSame('1.0101.11.00', Nbs::format(' 1.0101.11.00 '));
        self::assertSame('1.0402.11.10', Nbs::format('1.0402.11.10'));
    }

    /** @return iterable<string, array{string}> */
    public static function wrongShapes(): iterable
    {
        yield 'a short value' => ['1.0101.11'];
        yield 'a first digit that is not 1' => ['2.0101.11.00'];
        yield 'an empty value' => [''];
        yield 'too long' => [str_repeat('1', 257)];
    }

    #[DataProvider('wrongShapes')]
    public function testFormatAndParseRaiseInvalidInputNamingNbsR4(string $value): void
    {
        $this->expectInvalidInput('nbs.format', fn() => Nbs::format($value));
        $this->expectInvalidInput('nbs.parse', fn() => Nbs::parse($value));
    }

    public function testParseReturnsTheNineDigitCanonicalFormWithoutCheckingTheTable(): void
    {
        self::assertSame('101011100', Nbs::parse('1.0101.11.00'));
        self::assertSame('104021110', Nbs::parse('1.0402.11.10'));
    }

    /** @param \Closure(): mixed $call */
    private function expectInvalidInput(string $fn, \Closure $call): void
    {
        try {
            $call();
            self::fail("{$fn} must raise");
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame($fn, $e->function);
            self::assertSame('nbs.R4', $e->rule);
            self::assertNull($e->field);
        }
    }
}
