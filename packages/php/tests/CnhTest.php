<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Cnh;
use PHPUnit\Framework\TestCase;

final class CnhTest extends TestCase
{
    public function testKnownValues(): void
    {
        self::assertTrue(Cnh::isValid('52361898337'));
        self::assertTrue(Cnh::isValid('51000004282'));
        self::assertFalse(Cnh::isValid('11111111111'));
    }

    public function testCheckDigitRulesForRemainderTen(): void
    {
        // DV1 remainder 10 gives DV1 0 and the dsc step of 2 for DV2.
        self::assertTrue(Cnh::isValid('00000001801'));
        self::assertFalse(Cnh::isValid('00000001800'));
        // DV2 remainder 10 is written as 0.
        self::assertTrue(Cnh::isValid('00000000660'));
        self::assertFalse(Cnh::isValid('00000000661'));
    }

    public function testGenerateIsValid(): void
    {
        self::assertTrue(Cnh::isValid(Cnh::generate()));
    }

    protected function tearDown(): void
    {
        RandomScript::reset();
    }

    public function testGenerateDrawsAgainWhenTheDigitsAreAllZero(): void
    {
        RandomScript::use([0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 1, 0, 0, 0, 0, 0, 4, 2]);
        self::assertSame('51000004282', Cnh::generate());
    }
}
