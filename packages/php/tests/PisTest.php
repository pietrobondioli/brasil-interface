<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Pis;
use PHPUnit\Framework\TestCase;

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

    protected function tearDown(): void
    {
        RandomScript::reset();
    }

    public function testGenerateDrawsAgainWhenTheDigitsAreAllZero(): void
    {
        RandomScript::use([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0]);
        self::assertSame('12345678900', Pis::generate());
    }
}
