<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Internal\Random;
use BrasilInterface\Suframa;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class SuframaTest extends TestCase
{
    public function testIsValidAcceptsTheWorkedExamplesAndPadsAnEightDigitValue(): void
    {
        self::assertTrue(Suframa::isValid('200123459'));
        self::assertTrue(Suframa::isValid('010234560'));
        self::assertTrue(Suframa::isValid('600100235'));
        self::assertTrue(Suframa::isValid('10234560'), '8 digits are padded to 9 before the check');
        self::assertTrue(Suframa::isValid(" 200123459\n"), 'the ends are trimmed');
    }

    public function testIsValidRejectsAWrongCheckDigitAZeroZeroPrefixAndAWrongShape(): void
    {
        self::assertFalse(Suframa::isValid('200123450'), 'check digit wrong');
        self::assertFalse(Suframa::isValid('001234560'), '00 prefix, even with a right check digit');
        self::assertFalse(Suframa::isValid('12345678'), '012345678 has a wrong check digit');
        self::assertFalse(Suframa::isValid('1234567890'));
        self::assertFalse(Suframa::isValid(''));
        self::assertFalse(Suframa::isValid('20.012.345-9'), 'a separator is not allowed (DEC-155)');
        self::assertFalse(Suframa::isValid('200 123 459'), 'an inner space is not allowed');
    }

    public function testFormatAndParseGiveTheNineDigitsWithoutCheckingTheCheckDigit(): void
    {
        self::assertSame('012345678', Suframa::format('12345678'));
        self::assertSame('012345678', Suframa::parse('12345678'));
        self::assertSame('200123450', Suframa::format('200123450'));
        $this->expectInvalidInput('suframa.format', 'suframa.R4', static fn() => Suframa::format('001234560'));
        $this->expectInvalidInput('suframa.parse', 'suframa.R4', static fn() => Suframa::parse('001234560'));
    }

    /** @return iterable<string, array{string, string}> */
    public static function badValues(): iterable
    {
        yield 'a dot' => ['20.012.345-9', 'suframa.R2'];
        yield 'an inner space' => ['200 123 459', 'suframa.R2'];
        yield 'a letter' => ['12345678A', 'suframa.R1'];
        yield 'a superscript two' => ["12345678\u{B2}", 'suframa.R2'];
        yield 'non-ASCII digits' => ['١٢٣٤٥٦٧٨', 'suframa.R2'];
        yield 'ten digits' => ['1234567890', 'suframa.R1'];
        yield 'empty' => ['', 'suframa.R1'];
        yield 'too long' => [str_repeat('1', 257), 'suframa.R1'];
        yield 'not UTF-8' => ["\xFF", 'suframa.R1'];
    }

    #[DataProvider('badValues')]
    public function testFormatAndParseRaiseInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        $this->expectInvalidInput('suframa.format', $rule, static fn() => Suframa::format($value));
        $this->expectInvalidInput('suframa.parse', $rule, static fn() => Suframa::parse($value));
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

    public function testGenerateGivesNineDigitsWithNoZeroZeroPrefixThatPassIsValid(): void
    {
        for ($i = 0; $i < 2000; $i++) {
            $v = Suframa::generate();
            self::assertMatchesRegularExpression('/\A[0-9]{9}\z/', $v);
            self::assertStringStartsNotWith('00', $v);
            self::assertTrue(Suframa::isValid($v));
        }
    }

    public function testGenerateDrawsItsFirstTwoDigitsFromOneToNinetyNine(): void
    {
        try {
            Random::$source = static fn(int $min, int $max): int => $min;
            self::assertStringStartsWith('01', Suframa::generate());
            Random::$source = static fn(int $min, int $max): int => $max;
            self::assertStringStartsWith('99', Suframa::generate());
        } finally {
            RandomScript::reset();
        }
    }
}
