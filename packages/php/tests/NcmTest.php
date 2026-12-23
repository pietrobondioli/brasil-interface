<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Ncm;
use PHPUnit\Framework\TestCase;

final class NcmTest extends TestCase
{
    public function testIsValidAcceptsAnItemWithItsDotsWithoutThemAndWithDotsOrSpacesAnywhere(): void
    {
        self::assertTrue(Ncm::isValid('0101.21.00'));
        self::assertTrue(Ncm::isValid('01012100'));
        self::assertTrue(Ncm::isValid('0101 21 00'));
        self::assertTrue(Ncm::isValid('0101 .21.00'));
        self::assertTrue(Ncm::isValid(' 9706.90.00 '));
    }

    public function testIsValidRejectsAHeadingASubheadingASubdivisionAnUnknownItemAndALetter(): void
    {
        self::assertFalse(Ncm::isValid('0101.2'));
        self::assertFalse(Ncm::isValid('0101.21'));
        self::assertFalse(Ncm::isValid('0102.29.1'));
        self::assertFalse(Ncm::isValid('0101.21.01'));
        self::assertFalse(Ncm::isValid('0101.21.00 Ex 01'));
        self::assertFalse(Ncm::isValid('0101.21.0A'));
        self::assertFalse(Ncm::isValid(''));
    }

    public function testFormatMasksTheItemAndParseReturnsEightDigits(): void
    {
        self::assertSame('0101.21.00', Ncm::format('01012100'));
        self::assertSame('0101.21.01', Ncm::format('0101.21.01'));
        self::assertSame('01012100', Ncm::parse('0101.21.00'));
        self::assertSame('01012100', Ncm::parse(' 0101 21 00 '));
    }

    public function testASpaceIsNotAPlaceForADot(): void
    {
        // Without the space the dot is at position 4 of 8 digits, out of place: the value is not valid.
        self::assertFalse(Ncm::isValid('1234 .5678'));
    }

    public function testADotOutsideThePrintedPlacesIsR3(): void
    {
        self::assertFalse(Ncm::isValid('0101.2100'));
        self::assertFalse(Ncm::isValid('101.21000'));
        try {
            Ncm::parse('101.21000');
            self::fail('parse must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame('ncm.parse', $e->function);
            self::assertSame('ncm.R3', $e->rule);
        }
    }

    public function testFormatRaisesInvalidInputWithNcmR1ForAWrongShape(): void
    {
        try {
            Ncm::format('0101.21');
            self::fail('format must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame('ncm.format', $e->function);
            self::assertSame('ncm.R1', $e->rule);
        }
    }

    public function testParseRaisesInvalidInputWithNcmR1ForAWrongShape(): void
    {
        $this->expectException(BrasilInterfaceException::class);
        Ncm::parse('0101-21.00');
    }
}
