<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Cei;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class CeiTest extends TestCase
{
    public function testIsValidChecksTheShapeAndTheCheckDigit(): void
    {
        self::assertTrue(Cei::isValid('212345678916'));
        self::assertTrue(Cei::isValid('21.234.56789/16'));
        self::assertTrue(Cei::isValid('000000000000'), 'a check digit of 0 when t mod 10 is 0');
        self::assertTrue(Cei::isValid('000000000188'), 'the tens and units of the sum add to 12, so t is not reduced mod 10 first');
        self::assertFalse(Cei::isValid('212345678917'));
        self::assertFalse(Cei::isValid('21.234.56789/17'));
        self::assertFalse(Cei::isValid('21234567891'));
        self::assertFalse(Cei::isValid('21_234_56789_16'));
    }

    /** @return iterable<string, array{string, string}> */
    public static function badValues(): iterable
    {
        yield 'eleven digits' => ['21234567891', 'cei.R1'];
        yield 'thirteen digits' => ['2123456789161', 'cei.R1'];
        yield 'empty' => ['', 'cei.R1'];
        yield 'too long' => [str_repeat('1', 257), 'cei.R1'];
        yield 'a mark' => ['21_234_56789_16', 'cei.R2'];
        yield 'a letter' => ['21234567891A', 'cei.R2'];
        yield 'a fullwidth digit' => ['２１２３４５６７８９１６', 'cei.R2'];
    }

    #[DataProvider('badValues')]
    public function testFormatAndParseRaiseInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        $this->expectInvalidInput('cei.format', $rule, fn() => Cei::format($value));
        $this->expectInvalidInput('cei.parse', $rule, fn() => Cei::parse($value));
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
            self::assertNull($e->field);
        }
    }

    public function testFormatMasksTheCanonicalForm(): void
    {
        self::assertSame('21.234.56789/16', Cei::format(' 212345678916 '));
        self::assertSame('21.234.56789/17', Cei::format('212345678917'), 'format does not check the digit');
    }

    public function testParseReturnsTheTwelveDigits(): void
    {
        self::assertSame('212345678916', Cei::parse('21.234.56789/16'));
        self::assertSame('212345678917', Cei::parse('212345678917'), 'parse does not check the digit');
    }
}
