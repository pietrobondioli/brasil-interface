<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Cns;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class CnsTest extends TestCase
{
    public function testDefinitiveNumbersPassWhenTheCheckDigitIsRight(): void
    {
        self::assertTrue(Cns::isValid('123456789010000'));
        self::assertTrue(Cns::isValid('200055910360003'));
        self::assertTrue(Cns::isValid('111111111110000'));
        self::assertFalse(Cns::isValid('123456789010001'));
        self::assertFalse(Cns::isValid('111111111111111'));
    }

    public function testTheRemainderZeroCaseNeedsZeroThenZeroCheck(): void
    {
        self::assertTrue(Cns::isValid('100700000000000'));
        self::assertFalse(Cns::isValid('100700000000001'), 'check digit is not 0');
        self::assertFalse(Cns::isValid('100700000001000'), 'prefix is not 000');
    }

    public function testTheRemainderOneCaseNeedsZeroZeroOneThenACheckDigit(): void
    {
        self::assertTrue(Cns::isValid('100000000060018'));
        self::assertFalse(Cns::isValid('100000000060010'), 'check digit is not 8');
        self::assertFalse(Cns::isValid('100000000060008'), 'prefix is not 001');
    }

    public function testAnotherRemainderNeedsZeroZeroZeroAndTheComplementCheck(): void
    {
        self::assertTrue(Cns::isValid('123456789010000'));
        self::assertFalse(Cns::isValid('123456789011000'), 'prefix is not 000');
    }

    public function testProvisionalNumbersPassWhenTheWeightedSumIsAMultipleOf11(): void
    {
        self::assertTrue(Cns::isValid('700000000000005'));
        self::assertTrue(Cns::isValid('898001161218361'));
        self::assertTrue(Cns::isValid('900012345678906'));
        self::assertFalse(Cns::isValid('700000000000006'));
    }

    public function testAFirstDigitWithNoTypeIsFalse(): void
    {
        self::assertFalse(Cns::isValid('000000000000000'));
        self::assertFalse(Cns::isValid('300000000000000'));
    }

    public function testSpacesGoAndOtherSeparatorsDo(): void
    {
        self::assertTrue(Cns::isValid('123 456 789 010 000'));
        self::assertTrue(Cns::isValid("  123456789010000\t"));
        self::assertFalse(Cns::isValid('123.456.789-010000'));
        self::assertFalse(Cns::isValid('１２３４５６７８９０１００００'));
    }

    /** @return iterable<string, array{string}> */
    public static function notFifteenDigits(): iterable
    {
        yield 'fourteen digits' => ['12345678901000'];
        yield 'sixteen digits' => ['1234567890100000'];
        yield 'empty' => [''];
        yield 'over the cap' => [str_repeat('1', 257)];
    }

    #[DataProvider('notFifteenDigits')]
    public function testIsValidIsFalseForAWrongLength(string $value): void
    {
        self::assertFalse(Cns::isValid($value));
    }

    public function testFormatAndParseGiveTheFifteenCanonicalDigitsWithNoCheck(): void
    {
        self::assertSame('123456789010000', Cns::format('123 456 789 010 000'));
        self::assertSame('123456789010001', Cns::format('123456789010001'));
        self::assertSame('100000000060010', Cns::parse('  100000000060010  '));
        self::assertSame('700000000000006', Cns::parse('700000000000006'));
    }

    /** @return iterable<string, array{string, string}> */
    public static function wrongShapes(): iterable
    {
        yield 'five digits' => ['12345', 'cns.R1'];
        yield 'empty' => ['', 'cns.R1'];
        yield 'a dotted value' => ['123.456.789-010000', 'cns.R2'];
        yield 'a spaced value of eight digits' => ['1234 5678', 'cns.R1'];
        yield 'fullwidth digits' => ['１２３４５６７８９０１００００', 'cns.R2'];
    }

    #[DataProvider('wrongShapes')]
    public function testFormatAndParseRaiseInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        $this->expectInvalidInput('cns.format', $rule, fn() => Cns::format($value));
        $this->expectInvalidInput('cns.parse', $rule, fn() => Cns::parse($value));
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
