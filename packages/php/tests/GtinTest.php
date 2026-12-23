<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Gtin;
use BrasilInterface\GtinInfo;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class GtinTest extends TestCase
{
    /** @return iterable<string, array{string}> */
    public static function validGtins(): iterable
    {
        yield 'GTIN-8' => ['73513537'];
        yield 'GTIN-12' => ['036000291452'];
        yield 'GTIN-13' => ['6291041500213'];
        yield 'GTIN-14' => ['10614141000415'];
        yield 'GTIN-13 with a leading zero' => ['4006381333931'];
        yield 'GTIN-14 with a leading zero' => ['04006381333931'];
    }

    #[DataProvider('validGtins')]
    public function testAcceptsEachLengthWhenTheCheckDigitIsRight(string $value): void
    {
        self::assertTrue(Gtin::isValid($value));
    }

    /** @return iterable<string, array{string}> */
    public static function wrongCheckDigits(): iterable
    {
        yield 'GTIN-13' => ['6291041500214'];
        yield 'GTIN-8' => ['73513538'];
        yield 'GTIN-13, last digit moved' => ['6291041500210'];
    }

    #[DataProvider('wrongCheckDigits')]
    public function testRejectsAWrongCheckDigit(string $value): void
    {
        self::assertFalse(Gtin::isValid($value));
    }

    public function testTheCheckDigitIsZeroWhenTheWeightedSumIsAMultipleOfTen(): void
    {
        self::assertTrue(Gtin::isValid('50000050'));
        self::assertTrue(Gtin::isValid('00000000'));
        self::assertFalse(Gtin::isValid('50000058'));
        self::assertSame('0', Gtin::getInfo('50000050')->checkDigit);
    }

    /** @return iterable<string, array{string}> */
    public static function wrongLengths(): iterable
    {
        yield '7 digits' => ['1234567'];
        yield '9 digits' => ['123456789'];
        yield '10 digits' => ['1234567890'];
        yield '11 digits' => ['36000291452'];
        yield '15 digits' => ['123456789012345'];
        yield 'empty' => [''];
    }

    #[DataProvider('wrongLengths')]
    public function testAcceptsOnlyLengthsEightTwelveThirteenAndFourteen(string $value): void
    {
        self::assertFalse(Gtin::isValid($value));
    }

    public function testSpacesGoAndHyphensDotsAndFullWidthDigitsDoNot(): void
    {
        self::assertTrue(Gtin::isValid('4 006 381 333 931'));
        self::assertTrue(Gtin::isValid("  4006381333931\t"));
        self::assertFalse(Gtin::isValid('4006-381-333931'));
        self::assertFalse(Gtin::isValid('4006.381.333931'));
        self::assertFalse(Gtin::isValid('４００６３８１３３３９３１'));
    }

    public function testBlankAndOverTheCapAreFalse(): void
    {
        self::assertFalse(Gtin::isValid('   '));
        self::assertFalse(Gtin::isValid(str_repeat('0', 257)));
    }

    public function testGetInfoGivesTheTypeFromTheLengthTheValueAndTheCheckDigit(): void
    {
        self::assertEquals(new GtinInfo('GTIN-8', '73513537', '7'), Gtin::getInfo('73513537'));
        self::assertEquals(new GtinInfo('GTIN-12', '036000291452', '2'), Gtin::getInfo('036000291452'));
        self::assertEquals(new GtinInfo('GTIN-13', '6291041500213', '3'), Gtin::getInfo('6291041500213'));
        self::assertEquals(new GtinInfo('GTIN-14', '04006381333931', '1'), Gtin::getInfo('04006381333931'));
        self::assertEquals(new GtinInfo('GTIN-13', '4006381333931', '1'), Gtin::getInfo('4 006 381 333 931'));
    }

    public function testGetInfoRaisesInvalidInputForAWrongLength(): void
    {
        foreach (['1234567', ''] as $value) {
            try {
                Gtin::getInfo($value);
                self::fail('getInfo must raise');
            } catch (BrasilInterfaceException $e) {
                self::assertSame(ErrorKind::InvalidInput, $e->kind);
                self::assertSame('gtin.getInfo', $e->function);
                self::assertSame('gtin.R1', $e->rule);
            }
        }
    }

    public function testGetInfoRaisesInvalidCheckDigitForAWrongDigit(): void
    {
        try {
            Gtin::getInfo('6291041500214');
            self::fail('getInfo must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidCheckDigit, $e->kind);
            self::assertSame('gtin.getInfo', $e->function);
            self::assertSame('gtin.R3', $e->rule);
        }
    }
}
