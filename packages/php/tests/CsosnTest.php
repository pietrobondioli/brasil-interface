<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Csosn;
use PHPUnit\Framework\TestCase;

final class CsosnTest extends TestCase
{
    public function testIsValidAcceptsTheTenCodesOfAnnexIiiAWithSpacesAtTheEnds(): void
    {
        foreach (['101', '102', '103', '201', '202', '203', '300', '400', '500', '900'] as $v) {
            self::assertTrue(Csosn::isValid($v), $v);
        }
        self::assertTrue(Csosn::isValid(' 101 '));
    }

    public function testIsValidRejectsAnotherCodeAWrongLengthALetterASpaceInsideAndAnEmptyString(): void
    {
        foreach (['104', '000', '012', '1001', '10', 'A01', '1.01', ''] as $v) {
            self::assertFalse(Csosn::isValid($v), $v);
        }
    }
}
