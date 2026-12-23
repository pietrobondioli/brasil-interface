<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Generated\Registry;
use BrasilInterface\Passport;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class PassportTest extends TestCase
{
    public function testIsValidNeedsTwoLettersAndSixDigits(): void
    {
        self::assertTrue(Passport::isValid('CS265436'));
        self::assertTrue(Passport::isValid('fh123456'), 'letters fold to upper case');
        self::assertTrue(Passport::isValid('FH 123456'), 'a space is a separator');
        self::assertTrue(Passport::isValid('OO000000'));
        self::assertFalse(Passport::isValid('AB-123456'));
        self::assertFalse(Passport::isValid('FH12345'));
        self::assertFalse(Passport::isValid('1H123456'));
        self::assertFalse(Passport::isValid('ÉH123456'));
        self::assertFalse(Passport::isValid(''));
        self::assertFalse(Passport::isValid("\xFF"), 'bytes that are not UTF-8 are not a number');
        self::assertFalse(Passport::isValid(str_repeat('A', 257)), 'a value over the length cap is not a number');
    }

    public function testFormatAndParseReturnTheEightCharacterForm(): void
    {
        self::assertSame('FH123456', Passport::format('FH 123456'));
        self::assertSame('FH123456', Passport::format('fh123456'));
        self::assertSame('AB123456', Passport::parse('AB 123456'));
        self::assertSame('FH123456', Passport::parse(Passport::parse('fh 123456')), 'parse is idempotent');
    }

    /** @return iterable<string, array{string, string}> */
    public static function badValues(): iterable
    {
        yield 'seven characters' => ['FH12345', 'passport.R1'];
        yield 'empty' => ['', 'passport.R1'];
        yield 'a letter in a digit place' => ['FH12345A', 'passport.R1'];
        yield 'a hyphen makes nine characters' => ['AB-123456', 'passport.R1'];
        yield 'a hyphen in eight characters' => ['A-123456', 'passport.R2'];
        yield 'a newline in place 2' => ["F\n123456", 'passport.R2'];
        yield 'a digit for the first letter' => ['1H123456', 'passport.R2'];
        yield 'one letter only' => ['F1234567', 'passport.R2'];
        yield 'a letter in the digit places of eight characters' => ['1H12345A', 'passport.R1'];
        yield 'an accented letter' => ['ÉH123456', 'passport.R2'];
        yield 'bytes that are not UTF-8' => ["\xFF", 'passport.R1'];
        yield 'over the length cap' => [str_repeat('A', 257), 'passport.R1'];
        yield 'a space in eight characters' => ['F 1234567', 'passport.R2'];
    }

    public function testTheRegistryGeneratesAPassportNumber(): void
    {
        self::assertMatchesRegularExpression('/\A[A-Z]{2}[0-9]{6}\z/', Registry::call('passport.generate', [], []));
    }

    #[DataProvider('badValues')]
    public function testFormatAndParseRaiseInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        foreach (['passport.format' => Passport::format(...), 'passport.parse' => Passport::parse(...)] as $fn => $call) {
            try {
                $call($value);
                self::fail("{$fn} must raise");
            } catch (BrasilInterfaceException $e) {
                self::assertSame(ErrorKind::InvalidInput, $e->kind);
                self::assertSame($fn, $e->function);
                self::assertSame($rule, $e->rule);
                self::assertNull($e->field);
            }
        }
    }

    public function testGenerateDrawsTwoLettersAndSixDigits(): void
    {
        RandomScript::use([0, 25, 1, 2, 3, 4, 5, 6]);
        try {
            self::assertSame('AZ123456', Passport::generate());
        } finally {
            RandomScript::reset();
        }
    }

    public function testGenerateAlwaysPassesIsValid(): void
    {
        for ($i = 0; $i < 200; $i++) {
            self::assertTrue(Passport::isValid(Passport::generate()));
        }
    }
}
