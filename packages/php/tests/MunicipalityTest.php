<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Municipality;
use PHPUnit\Framework\TestCase;

final class MunicipalityTest extends TestCase
{
    public function testGetByCodeReadsTheRowOrNull(): void
    {
        $belem = Municipality::getByCode('1501402');
        self::assertNotNull($belem);
        self::assertSame('Belém', $belem->name);
        self::assertSame('PA', $belem->uf);
        self::assertSame('1501402', $belem->code);
        self::assertSame('5300108', Municipality::getByCode(' 5300108 ')?->code);
        self::assertNull(Municipality::getByCode('9999999'));
        self::assertNull(Municipality::getByCode('123'));
        self::assertNull(Municipality::getByCode(1501402));
    }

    public function testGetCodeByNameIgnoresAccentsCaseAndSpacing(): void
    {
        self::assertSame('1501402', Municipality::getCodeByName('Belém', 'PA'));
        self::assertSame('1501402', Municipality::getCodeByName('Belem', 'pa'));
        self::assertSame('1501402', Municipality::getCodeByName('  BELÉM ', 'PA'));
        self::assertSame('3550308', Municipality::getCodeByName('São  Paulo', 'SP'));
        self::assertSame('3550308', Municipality::getCodeByName('Sao Paulo', 'SP'));
    }

    public function testGetCodeByNameIsNullWhenNothingMatches(): void
    {
        self::assertNull(Municipality::getCodeByName('Belém', 'SP'));
        self::assertNull(Municipality::getCodeByName('Nao existe', 'SP'));
        self::assertNull(Municipality::getCodeByName('', 'PA'));
        self::assertNull(Municipality::getCodeByName('   ', 'PA'));
        self::assertNull(Municipality::getCodeByName(42, 'PA'));
    }

    public function testAnUnknownUfIsInvalidArgument(): void
    {
        try {
            Municipality::getCodeByName('Belém', 'XX');
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidArgument, $e->kind);
            self::assertSame('municipality.getCodeByName', $e->function);
        }
    }
}
