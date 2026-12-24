<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Mode;
use BrasilInterface\VoterId;
use PHPUnit\Framework\TestCase;

final class VoterIdTest extends TestCase
{
    public function testStrictModeIsStricterThanPermissive(): void
    {
        self::assertTrue(VoterId::isValid('100000010108', mode: Mode::Permissive));
        self::assertFalse(VoterId::isValid('100000010108', mode: Mode::Strict));
    }

    public function testAStrictModeNumberIsValid(): void
    {
        self::assertTrue(VoterId::isValid('102345670388', mode: Mode::Strict));
    }

    public function testGenerateIsValidInStrictMode(): void
    {
        self::assertTrue(VoterId::isValid(VoterId::generate(), mode: Mode::Strict));
    }

    public function testGetInfoReturnsUf(): void
    {
        self::assertSame('RJ', VoterId::getInfo('102345670388')->uf);
    }

    public function testGetInfoRejectsUfOutsideRange(): void
    {
        try {
            VoterId::getInfo('123456789900');
            self::fail('expected invalid_input');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
        }
    }
}
