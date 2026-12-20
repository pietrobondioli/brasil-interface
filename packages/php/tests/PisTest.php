<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Pis;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\TestCase;

#[CoversClass(Pis::class)]
final class PisTest extends TestCase
{
    public function testRejectsAllZeros(): void
    {
        self::assertFalse(Pis::isValid('00000000000'));
        self::assertTrue(Pis::isValid('100.27230.88-8'));
    }

    public function testFormatMasks(): void
    {
        self::assertSame('100.27230.88-8', Pis::format('10027230888'));
    }
}
