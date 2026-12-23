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
            new ClassTribInfo('550029', 'Zona de Processamento de Exportação', '550'),
            ClassTrib::get('550029'),
        );
        self::assertEquals(new ClassTribInfo('410999', 'Operações não onerosas sem previsão de tributação, não especificadas anteriormente', '410'), ClassTrib::get('41 0999'));
    }

    public function testGetGivesNullForAnUnknownCodeAndAMalformedKey(): void
    {
        self::assertNull(ClassTrib::get('000007'));
        self::assertNull(ClassTrib::get('000-001'));
        self::assertNull(ClassTrib::get(str_repeat('0', 257)));
    }
}
