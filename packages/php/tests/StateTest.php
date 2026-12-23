<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\State;
use PHPUnit\Framework\TestCase;

final class StateTest extends TestCase
{
    public function testGetByIbgeCodeReadsTheRowOrNull(): void
    {
        $sp = State::getByIbgeCode('35');
        self::assertNotNull($sp);
        self::assertSame('35', $sp->ibgeCode);
        self::assertSame('SP', $sp->uf);
        self::assertSame('São Paulo', $sp->name);
        self::assertSame('SE', $sp->region);
        self::assertSame('DF', State::getByIbgeCode(' 53 ')?->uf);
        self::assertNull(State::getByIbgeCode('99'));
        self::assertNull(State::getByIbgeCode('3'));
        self::assertNull(State::getByIbgeCode('003'));
        self::assertNull(State::getByIbgeCode('SP'));
        self::assertNull(State::getByIbgeCode(str_repeat('1', 257)), 'a value over the length cap is not a code');
        self::assertNull(State::getByIbgeCode("\xFF"), 'bytes that are not UTF-8 are not a code');
    }

    public function testGetNameByCodeReadsTheNameOrNull(): void
    {
        self::assertSame('São Paulo', State::getNameByCode('35'));
        self::assertNull(State::getNameByCode('99'));
    }

    public function testGetCodeByNameIgnoresAccentsCaseAndSpacing(): void
    {
        self::assertSame('15', State::getCodeByName('Pará'));
        self::assertSame('15', State::getCodeByName('para'));
        self::assertSame('35', State::getCodeByName('sao  paulo'));
        self::assertSame('35', State::getCodeByName('  São   Paulo '));
        self::assertSame('52', State::getCodeByName('GOIAS'));
    }

    public function testGetCodeByNameIsNullWhenNothingMatches(): void
    {
        self::assertNull(State::getCodeByName('Par'), 'a partial name does not match');
        self::assertNull(State::getCodeByName(''));
        self::assertNull(State::getCodeByName('Fernando de Noronha'), 'the archipelago is not a UF');
        self::assertNull(State::getCodeByName(str_repeat('a', 257)), 'a value over the length cap matches nothing');
    }

    public function testGetTimezoneReturnsTheOffsetText(): void
    {
        self::assertSame('-05:00', State::getTimezone('AC'));
        self::assertSame('-03:00', State::getTimezone('DF'));
        self::assertSame('-04:00', State::getTimezone('MS'));
        self::assertSame('-03:00', State::getTimezone('sp'));
    }

    public function testGetTimezoneRaisesUnsupportedForAmazonas(): void
    {
        $error = self::raised(static fn() => State::getTimezone('AM'));
        self::assertSame(ErrorKind::Unsupported, $error->kind);
        self::assertSame('state.getTimezone', $error->function);
        self::assertSame('state.R11', $error->rule);
        self::assertNull($error->field);
    }

    public function testGetTimezoneRaisesInvalidArgumentForAnUnknownUf(): void
    {
        $error = self::raised(static fn() => State::getTimezone('XX'));
        self::assertSame(ErrorKind::InvalidArgument, $error->kind);
        self::assertSame('state.getTimezone', $error->function);
        self::assertSame('state.R5', $error->rule);
        self::assertSame('uf', $error->field);
    }

    public function testGetCapitalReturnsTheMunicipalityName(): void
    {
        self::assertSame('São Paulo', State::getCapital('SP'));
        self::assertSame('Brasília', State::getCapital('DF'));
        self::assertSame('Rio Branco', State::getCapital('AC'));
        self::assertSame('Manaus', State::getCapital('am'), 'AM has a capital though its timezone is unsupported');
    }

    public function testGetCapitalRaisesInvalidArgumentForAnUnknownUf(): void
    {
        $error = self::raised(static fn() => State::getCapital('XX'));
        self::assertSame(ErrorKind::InvalidArgument, $error->kind);
        self::assertSame('state.getCapital', $error->function);
        self::assertSame('state.R5', $error->rule);
        self::assertSame('uf', $error->field);
    }

    public function testListReturnsTheTwentySevenStatesInCodeOrder(): void
    {
        $all = State::list();
        self::assertCount(27, $all);
        self::assertSame('11', $all[0]->ibgeCode);
        self::assertSame('RO', $all[0]->uf);
        self::assertSame('53', $all[26]->ibgeCode);
        self::assertSame('AM', $all[2]->uf, 'Amazonas is listed though its timezone is unsupported');
        $codes = array_map(static fn($s) => $s->ibgeCode, $all);
        $sorted = $codes;
        sort($sorted);
        self::assertSame($sorted, $codes, 'the list is sorted by IBGE code');
    }

    public function testListByRegionFiltersOneRegion(): void
    {
        $southeast = State::listByRegion('SE');
        self::assertSame(['MG', 'ES', 'RJ', 'SP'], array_map(static fn($s) => $s->uf, $southeast));
        self::assertCount(7, State::listByRegion(' n '), 'the region is trimmed and folded to upper case');
    }

    public function testRegionAndUfHaveNoLengthCap(): void
    {
        $spaces = str_repeat(' ', 300);
        self::assertCount(7, State::listByRegion('N' . $spaces), 'a region over 256 code points is still trimmed and read');
        self::assertSame('-03:00', State::getTimezone('SP' . $spaces));
        self::assertNull(State::getByIbgeCode('35' . $spaces), 'an identifier over the cap is not a code (C-NORM-8)');
    }

    public function testListByRegionRaisesInvalidArgumentForAnUnknownRegion(): void
    {
        foreach (['XX', '', 'S E', 'NNE'] as $region) {
            $error = self::raised(static fn() => State::listByRegion($region));
            self::assertSame(ErrorKind::InvalidArgument, $error->kind);
            self::assertSame('state.listByRegion', $error->function);
            self::assertSame('state.R6', $error->rule);
            self::assertSame('region', $error->field);
        }
    }

    public function testGetRegionsReturnsTheFiveRegionsByCode(): void
    {
        $regions = State::getRegions();
        self::assertSame(['CO', 'N', 'NE', 'S', 'SE'], array_map(static fn($r) => $r->code, $regions));
        self::assertSame('Sudeste', $regions[4]->name);
    }

    /** The error a call raises, or a failed test when it returns. */
    private static function raised(\Closure $call): BrasilInterfaceException
    {
        try {
            $call();
        } catch (BrasilInterfaceException $e) {
            return $e;
        }
        self::fail('expected a BrasilInterfaceException');
    }
}
