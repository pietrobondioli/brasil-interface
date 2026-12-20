<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Internal\Normalise;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\TestCase;

#[CoversClass(Normalise::class)]
final class NormaliseTest extends TestCase
{
    public function testTrimsOnlyUnicodeWhiteSpace(): void
    {
        self::assertSame('1', Normalise::canonical("\u{a0}1\u{2028}", '', '/\A1\z/'));
        self::assertNull(Normalise::canonical("\u{feff}1", '', '/\A1\z/'));
    }

    public function testCountsCodePointsNotBytes(): void
    {
        $at_cap = str_repeat('é', 256); // 512 bytes, 256 code points
        self::assertSame($at_cap, Normalise::canonical($at_cap, '', '/\A.+\z/u'));
        self::assertNull(Normalise::canonical($at_cap . 'é', '', '/\A.+\z/u'));
    }
}
