<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Mode;
use BrasilInterface\Vin;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class VinTest extends TestCase
{
    public function testPermissiveChecksShapeAndModelYearOnly(): void
    {
        self::assertTrue(Vin::isValid('5GZCZ43D13S812715'));
        self::assertTrue(Vin::isValid('SGZCZ43D13S812715'), 'a wrong check digit is not checked');
        self::assertTrue(Vin::isValid('1M8GDM9A0KP042788'));
        self::assertTrue(Vin::isValid('WP0ZZZ99ZTS392124'));
        self::assertTrue(Vin::isValid('5GZCZ43D13S812715', Mode::Permissive));
    }

    public function testStrictChecksTheCheckDigit(): void
    {
        self::assertTrue(Vin::isValid('5GZCZ43D13S812715', Mode::Strict), 'a digit check digit');
        self::assertTrue(Vin::isValid('1M8GDM9AXKP042788', Mode::Strict), 'X when the sum mod 11 is 10');
        self::assertFalse(Vin::isValid('SGZCZ43D13S812715', Mode::Strict), 'S is worth 2');
        self::assertFalse(Vin::isValid('1M8GDM9A0KP042788', Mode::Strict));
        self::assertFalse(Vin::isValid('WP0ZZZ99ZTS392124', Mode::Strict));
        self::assertFalse(Vin::isValid('KLATF08Y1VB363636', Mode::Strict));
    }

    public function testCaseAndSpacesAreNormalised(): void
    {
        self::assertTrue(Vin::isValid('1m8gdm9axkp042788', Mode::Strict));
        self::assertTrue(Vin::isValid('1M8GDM9A XKP042788', Mode::Strict), 'a space is a separator');
        self::assertTrue(Vin::isValid(' 1M8GDM9AXKP042788 ', Mode::Strict), 'the value is trimmed');
    }

    public function testBadShapeIsFalse(): void
    {
        self::assertFalse(Vin::isValid(''));
        self::assertFalse(Vin::isValid('1M8GDM9AXKP04278'), 'sixteen characters');
        self::assertFalse(Vin::isValid('1M8GDM9AXKP0427880'), 'eighteen characters');
        self::assertFalse(Vin::isValid('1M8GDM9AIKP042788'), 'the letter I is not used');
        self::assertFalse(Vin::isValid('1M8GDM9AOKP042788'), 'the letter O is not used');
        self::assertFalse(Vin::isValid('1M8GDM9A-KP042788'), 'a hyphen is not a separator');
        self::assertFalse(Vin::isValid("\xFF"), 'bytes that are not UTF-8');
        self::assertFalse(Vin::isValid(str_repeat('1', 257)), 'a value over the length cap');
    }

    /** @return iterable<string, array{string}> */
    public static function badModelYears(): iterable
    {
        yield 'U' => ['1M8GDM9AXUP042788'];
        yield 'Z' => ['1M8GDM9AXZP042788'];
        yield 'zero' => ['1M8GDM9AX0P042788'];
    }

    #[DataProvider('badModelYears')]
    public function testAModelYearCodeOutsideTheSetIsFalse(string $value): void
    {
        self::assertFalse(Vin::isValid($value));
        self::assertFalse(Vin::isValid($value, Mode::Strict));
    }
}
