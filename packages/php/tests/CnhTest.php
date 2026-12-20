<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Cnh;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\TestCase;

#[CoversClass(Cnh::class)]
final class CnhTest extends TestCase
{
    public function testKnownValues(): void
    {
        self::assertTrue(Cnh::isValid('62472927637'));
        self::assertTrue(Cnh::isValid('54321987682'));
        self::assertFalse(Cnh::isValid('11111111111'));
    }

    public function testGenerateIsValid(): void
    {
        self::assertTrue(Cnh::isValid(Cnh::generate()));
    }
}
