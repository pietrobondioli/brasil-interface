<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Renavam;
use PHPUnit\Framework\TestCase;

final class RenavamTest extends TestCase
{
    public function testNineDigitCodeIsPaddedToEleven(): void
    {
        self::assertTrue(Renavam::isValid('123456789'));
        self::assertTrue(Renavam::isValid('00123456789'));
        self::assertFalse(Renavam::isValid('00123456780'));
    }

    public function testGenerateIsValid(): void
    {
        self::assertTrue(Renavam::isValid(Renavam::generate()));
    }
}
