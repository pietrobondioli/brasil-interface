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

    public function testListGivesEveryMunicipalityInCodeOrder(): void
    {
        $everyone = Municipality::list();

        self::assertCount(5571, $everyone);
        self::assertSame('1100015', $everyone[0]->code);
        self::assertSame("Alta Floresta D'Oeste", $everyone[0]->name);
        self::assertSame('RO', $everyone[0]->uf);
        self::assertSame('5300108', $everyone[5570]->code);
        self::assertSame('Brasília', $everyone[5570]->name);
        self::assertSame('DF', $everyone[5570]->uf);
    }

    public function testListByAreaCodeGivesTheMunicipalitiesOfTheDddInCodeOrder(): void
    {
        $rows = Municipality::listByAreaCode(' 69 ');

        self::assertCount(52, $rows);
        self::assertSame('1100015', $rows[0]->code);
    }

    public function testListByAreaCodeNamesR11ForAWrongShapeAndForAnUnknownDdd(): void
    {
        foreach (['6', '10'] as $ddd) {
            try {
                Municipality::listByAreaCode($ddd);
                self::fail('expected invalid_input');
            } catch (BrasilInterfaceException $e) {
                self::assertSame(ErrorKind::InvalidInput, $e->kind);
                self::assertSame('municipality.R11', $e->rule);
            }
        }
    }
}
