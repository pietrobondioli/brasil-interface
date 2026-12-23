<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\CstIbsCbs;
use BrasilInterface\CstIbsCbsInfo;
use PHPUnit\Framework\TestCase;

final class CstIbsCbsTest extends TestCase
{
    public function testIsValidAcceptsTheThreeDigitsWithSpacesAtAnyPlaceAndAtTheEnds(): void
    {
        self::assertTrue(CstIbsCbs::isValid('830'));
        self::assertTrue(CstIbsCbs::isValid(' 410 '));
        self::assertTrue(CstIbsCbs::isValid('4 10'));
    }

    public function testIsValidRejectsACodeNotOnThePageAWrongLengthAndALetterO(): void
    {
        self::assertFalse(CstIbsCbs::isValid('001'));
        self::assertFalse(CstIbsCbs::isValid('00'));
        self::assertFalse(CstIbsCbs::isValid('0000'));
        self::assertFalse(CstIbsCbs::isValid('41O'));
        self::assertFalse(CstIbsCbs::isValid(''));
    }

    public function testGetReturnsTheRecordAndNullForAnUnknownCode(): void
    {
        self::assertEquals(new CstIbsCbsInfo('410', 'Imunidade e não incidência', '2025-05-01', null), CstIbsCbs::get('410'));
        self::assertNull(CstIbsCbs::get('001'));
        self::assertNull(CstIbsCbs::get(''));
    }
}
