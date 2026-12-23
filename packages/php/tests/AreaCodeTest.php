<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\AreaCode;
use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\TestCase;

final class AreaCodeTest extends TestCase
{
    public function testGetByMunicipalityCodeGivesTheDddOrNull(): void
    {
        self::assertSame('69', AreaCode::getByMunicipalityCode('1100015'));
        self::assertSame('61', AreaCode::getByMunicipalityCode(' 5300 108 '));
        self::assertNull(AreaCode::getByMunicipalityCode('9999999'));
        self::assertNull(AreaCode::getByMunicipalityCode('110001'));
    }

    public function testGetInfoGivesTheDddAndItsSortedStates(): void
    {
        $info = AreaCode::getInfo('61');

        self::assertSame('61', $info->ddd);
        self::assertSame(['DF', 'GO'], $info->states);
        self::assertSame(['SP'], AreaCode::getInfo('11')->states);
    }

    public function testGetInfoNamesR4ForAWrongShapeAndR1ForAnUnknownDdd(): void
    {
        try {
            AreaCode::getInfo('1');
            self::fail('expected invalid_input');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame('areaCode.R4', $e->rule);
        }

        try {
            AreaCode::getInfo('10');
            self::fail('expected invalid_input');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame('areaCode.R1', $e->rule);
        }
    }

    public function testListByStateGivesTheSortedDddsOfTheUf(): void
    {
        self::assertSame(['61'], AreaCode::listByState('df'));
        self::assertSame('11', AreaCode::listByState('SP')[0]);
    }

    public function testListByStateNamesUfOnAnUnknownUf(): void
    {
        try {
            AreaCode::listByState('XX');
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidArgument, $e->kind);
            self::assertSame('C-NORM-9', $e->rule);
            self::assertSame('uf', $e->field);
        }
    }
}
