<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Cno;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class CnoTest extends TestCase
{
    public function testIsValidChecksTheShapeAndTheCheckDigit(): void
    {
        self::assertTrue(Cno::isValid('212345678916'));
        self::assertTrue(Cno::isValid('21.234.56789/16'));
        self::assertTrue(Cno::isValid('000000000000'), 'a check digit of 0 when t mod 10 is 0');
        self::assertTrue(Cno::isValid('000000000188'), 'the tens and units of the sum add to 12, so t is not reduced mod 10 first');
        self::assertFalse(Cno::isValid('212345678917'));
        self::assertFalse(Cno::isValid('21.234.56789/17'));
        self::assertFalse(Cno::isValid('21234567891'));
        self::assertFalse(Cno::isValid('21_234_56789_16'));
    }

    /** @return iterable<string, array{string, string}> */
    public static function badValues(): iterable
    {
        yield 'eleven digits' => ['21234567891', 'cno.R1'];
        yield 'thirteen digits' => ['2123456789161', 'cno.R1'];
        yield 'empty' => ['', 'cno.R1'];
        yield 'too long' => [str_repeat('1', 257), 'cno.R1'];
        yield 'a mark' => ['21_234_56789_16', 'cno.R2'];
        yield 'a letter' => ['21234567891A', 'cno.R2'];
        yield 'a fullwidth digit' => ['２１２３４５６７８９１６', 'cno.R2'];
    }

    #[DataProvider('badValues')]
    public function testFormatAndParseRaiseInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        $this->expectInvalidInput('cno.format', $rule, fn() => Cno::format($value));
        $this->expectInvalidInput('cno.parse', $rule, fn() => Cno::parse($value));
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
        self::assertSame('21.234.56789/16', Cno::format(' 212345678916 '));
        self::assertSame('21.234.56789/17', Cno::format('212345678917'), 'format does not check the digit');
    }

    public function testParseReturnsTheTwelveDigits(): void
    {
        self::assertSame('212345678916', Cno::parse('21.234.56789/16'));
        self::assertSame('212345678917', Cno::parse('212345678917'), 'parse does not check the digit');
    }
}
