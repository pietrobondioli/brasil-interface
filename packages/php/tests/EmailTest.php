<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Email;
use PHPUnit\Framework\TestCase;

final class EmailTest extends TestCase
{
    public function testAcceptsAPlainAddress(): void
    {
        self::assertTrue(Email::isValid('pietro@example.com'));
    }

    public function testRejectsAMissingAtSignOrASecondOne(): void
    {
        self::assertFalse(Email::isValid('userexample.com'));
        self::assertFalse(Email::isValid('a@b@c'));
    }

    public function testTheLabelLimitIsSixtyThreeCharacters(): void
    {
        self::assertTrue(Email::isValid('user@' . str_repeat('a', 63) . '.com'));
        self::assertFalse(Email::isValid('user@' . str_repeat('a', 64) . '.com'));
    }

    public function testTheLocalPartHasNoLengthLimit(): void
    {
        self::assertTrue(Email::isValid(str_repeat('a', 200) . '@example.com'));
    }

    public function testRejectsNonAsciiLetters(): void
    {
        self::assertFalse(Email::isValid('usuário@exemplo.com.br'));
    }

    public function testTrimsBeforeTheCheck(): void
    {
        self::assertTrue(Email::isValid("\tuser@example.com "));
    }

    public function testTheWholeValueIsCappedAt256CodePoints(): void
    {
        self::assertTrue(Email::isValid(str_repeat('a', 244) . '@example.com'));
        self::assertFalse(Email::isValid(str_repeat('a', 245) . '@example.com'));
    }
}
