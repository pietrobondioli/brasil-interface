<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Cst;
use PHPUnit\Framework\TestCase;

final class CstTest extends TestCase
{
    public function testIsValidAcceptsAnOriginFromZeroToEightWithATableBCodeInForce(): void
    {
        foreach (['000', '102', '590', '500', '051', '090', '040', '041', '015', '053', '061', '070'] as $v) {
            self::assertTrue(Cst::isValid($v), $v);
        }
        self::assertTrue(Cst::isValid(' 590 '));
    }

    public function testIsValidRejectsRevokedCodesAnOriginOfNineAndWrongShapes(): void
    {
        foreach (['012', '013', '052', '072', '074', '101', '900', '930', '00', '0000', 'A00', '0A0', '0.00', ''] as $v) {
            self::assertFalse(Cst::isValid($v), $v);
        }
    }
}
