<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Caepf;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class CaepfTest extends TestCase
{
    public function testIsValidChecksTheShapeAndBothCheckDigits(): void
    {
        self::assertTrue(Caepf::isValid('12345678900100'));
        self::assertTrue(Caepf::isValid('123.456.789/001-00'));
        self::assertTrue(Caepf::isValid(' 123 456 789 001 00 '));
        self::assertTrue(Caepf::isValid('000.000.000/006-16'), 'remainder 10 gives DV1 0');
        self::assertFalse(Caepf::isValid('12345678900101'), 'DV2 is wrong');
        self::assertFalse(Caepf::isValid('123.456.789/001-01'));
        self::assertFalse(Caepf::isValid('000.000.000/006-17'));
        self::assertFalse(Caepf::isValid('123_456_789_001_00'));
    }

    /** @return iterable<string, array{string, string}> */
    public static function badValues(): iterable
    {
        yield 'thirteen digits' => ['1234567890010', 'caepf.R1'];
        yield 'fifteen digits' => ['123456789001000', 'caepf.R1'];
        yield 'empty' => ['', 'caepf.R1'];
        yield 'too long' => [str_repeat('1', 257), 'caepf.R1'];
        yield 'a mark' => ['123_456_789_001_00', 'caepf.R2'];
        yield 'a letter' => ['1234567890010A', 'caepf.R2'];
        yield 'a fullwidth digit' => ['１２３４５６７８９００１００', 'caepf.R2'];
    }

    #[DataProvider('badValues')]
    public function testFormatAndParseRaiseInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        $this->expectInvalidInput('caepf.format', $rule, fn() => Caepf::format($value));
        $this->expectInvalidInput('caepf.parse', $rule, fn() => Caepf::parse($value));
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
        self::assertSame('123.456.789/001-00', Caepf::format(' 123 456 789 001 00 '));
        self::assertSame('123.456.789/001-01', Caepf::format('12345678900101'), 'format does not check the digits');
    }

    public function testParseReturnsTheFourteenDigits(): void
    {
        self::assertSame('12345678900100', Caepf::parse('123.456.789/001-00'));
        self::assertSame('12345678900101', Caepf::parse('12345678900101'), 'parse does not check the digits');
    }
}
