<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Cbo;
use BrasilInterface\CboInfo;
use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Generated\CboData;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class CboTest extends TestCase
{
    public function testParseAcceptsSixDigitsOrThePrintedFormWithSpacesAnywhere(): void
    {
        self::assertSame('010105', Cbo::parse('010105'));
        self::assertSame('010105', Cbo::parse('0101-05'));
        self::assertSame('010105', Cbo::parse(' 0101 - 05 '));
        self::assertSame('010105', Cbo::parse('010 105'));
        self::assertSame('010105', Cbo::parse("010105\n"));
    }

    public function testFormatGivesThePrintedMaskWithoutCheckingTheList(): void
    {
        self::assertSame('6125-10', Cbo::format('612510'));
        self::assertSame('0101-06', Cbo::format('010106'));
    }

    /** @return iterable<string, array{string}> */
    public static function symbols(): iterable
    {
        yield 'a dot' => ['0101.05'];
        yield 'a hyphen at index 3' => ['010-105'];
        yield 'a hyphen at index 5' => ['01010-5'];
        yield 'a hyphen at the end' => ['010105-'];
        yield 'a newline inside' => ["0101\n05"];
    }

    #[DataProvider('symbols')]
    public function testASymbolOrAHyphenOffItsPlaceIsR2(string $value): void
    {
        $this->expectInvalidInput('cbo.parse', 'cbo.R2', fn() => Cbo::parse($value));
    }

    /** @return iterable<string, array{string, string}> */
    public static function wrongShapes(): iterable
    {
        yield 'five digits' => ['01010', 'cbo.R1'];
        yield 'seven digits' => ['0101050', 'cbo.R1'];
        yield 'a short hyphenated form' => ['0101-5', 'cbo.R1'];
        yield 'a letter O' => ['0101O5', 'cbo.R1'];
        yield 'fullwidth digits' => ['０１０１０５', 'cbo.R2'];
        yield 'an accent' => ['010105é', 'cbo.R2'];
        yield 'empty' => ['', 'cbo.R1'];
        yield 'blank' => ['   ', 'cbo.R1'];
    }

    #[DataProvider('wrongShapes')]
    public function testAWrongLengthOrNonDigitNamesItsRule(string $value, string $rule): void
    {
        $this->expectInvalidInput('cbo.format', $rule, fn() => Cbo::format($value));
    }

    public function testTheCapComesBeforeTheSymbolCheckAndCountsCodePointsBeforeTheTrim(): void
    {
        $astral = "\u{1F642}";
        self::assertTrue(Cbo::isValid('010105' . str_repeat(' ', 250)));
        self::assertFalse(Cbo::isValid('010105' . str_repeat(' ', 251)));
        $this->expectInvalidInput('cbo.parse', 'cbo.R1', fn() => Cbo::parse('.' . str_repeat(' ', 256)));
        $this->expectInvalidInput('cbo.parse', 'cbo.R2', fn() => Cbo::parse('.' . str_repeat($astral, 129)));
        $this->expectInvalidInput('cbo.parse', 'cbo.R1', fn() => Cbo::parse('.' . str_repeat($astral, 256)));
        $this->expectInvalidInput('cbo.parse', 'cbo.R2', fn() => Cbo::parse('01.A'));
    }

    public function testIsValidAndGetAreFalseAndNullForAMalformedValue(): void
    {
        self::assertFalse(Cbo::isValid('0101.05'));
        self::assertNull(Cbo::get('0101.05'));
    }

    public function testGetReturnsTheRecordOfACodeInTheList(): void
    {
        self::assertEquals(new CboInfo('010105', 'Oficial general da aeronáutica'), Cbo::get('0101-05'));
        self::assertSame('Economista', Cbo::get('251205')?->title);
        self::assertNull(Cbo::get('010106'));
        self::assertFalse(Cbo::isValid('010106'));
    }

    public function testTheTableHolds2694CodesEachValidWithItsTitle(): void
    {
        self::assertCount(2694, CboData::CBO);
        foreach (CboData::CBO as [$code, $title]) {
            self::assertTrue(Cbo::isValid($code), $code);
            self::assertEquals(new CboInfo($code, $title), Cbo::get($code));
        }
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
}
