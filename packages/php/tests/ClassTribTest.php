<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\ClassTrib;
use BrasilInterface\ClassTribInfo;
use PHPUnit\Framework\TestCase;

final class ClassTribTest extends TestCase
{
    public function testIsValidAcceptsTheSixDigitsWithSpacesAtAnyPlaceAndAtTheEnds(): void
    {
        self::assertTrue(ClassTrib::isValid('000001'));
        self::assertTrue(ClassTrib::isValid(' 410999 '));
        self::assertTrue(ClassTrib::isValid('41 0999'));
        self::assertTrue(ClassTrib::isValid('000006'));
    }

    public function testIsValidRejectsACodeNotOnThePageAWrongLengthAHyphenADotAndALetter(): void
    {
        self::assertFalse(ClassTrib::isValid('000007'));
        self::assertFalse(ClassTrib::isValid('999999'));
        self::assertFalse(ClassTrib::isValid('000-001'));
        self::assertFalse(ClassTrib::isValid('000.001'));
        self::assertFalse(ClassTrib::isValid('00001'));
        self::assertFalse(ClassTrib::isValid("0000\u{E9}1"));
        self::assertFalse(ClassTrib::isValid(''));
    }

    public function testGetReturnsTheRecordWithItsCst(): void
    {
        self::assertEquals(
            new ClassTribInfo('550029', 'Zona de Processamento de Exportação', '550', '2026-01-01', null),
            ClassTrib::get('550029'),
        );
        self::assertSame('410', ClassTrib::get('41 0999')?->cst);
    }

    public function testGetKeepsAnEndedCodeWithItsEndDate(): void
    {
        self::assertTrue(ClassTrib::isValid('220001'));
        $info = ClassTrib::get('220001');
        self::assertNotNull($info);
        self::assertSame('2025-05-05', $info->validFrom);
        self::assertSame('2026-01-01', $info->validUntil);
    }

    public function testGetGivesNullForAnUnknownCodeAndAMalformedKey(): void
    {
        self::assertNull(ClassTrib::get('000007'));
        self::assertNull(ClassTrib::get('000-001'));
        self::assertNull(ClassTrib::get(str_repeat('0', 257)));
    }
}
