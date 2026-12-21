<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\CnaeSubclass;
use BrasilInterface\Apis\Ibge;
use BrasilInterface\Apis\Internal\Client;
use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Reply;
use PHPUnit\Framework\TestCase;

/** The IBGE readers with the transport seam: every field read, the empty answer, and the unknown shapes. */
final class IbgeTest extends TestCase
{
    private const STATE_RO = '{"id":11,"sigla":"RO","nome":"Rondônia","regiao":{"id":1,"sigla":"N","nome":"Norte"}}';
    private const STATE_SP = '{"id":"35","sigla":"SP","nome":"São Paulo","regiao":{"id":3,"sigla":"SE","nome":"Sudeste"}}';
    private const MUNICIPALITY_BELEM = '{"id":1501402,"nome":"Belém","regiao-imediata":{"regiao-intermediaria":{"UF":{"sigla":"PA"}}}}';

    protected function tearDown(): void
    {
        Http::$transport = null;
    }

    public function testStatesAreReadAndSortedByUf(): void
    {
        $this->answer('[' . self::STATE_SP . ',' . self::STATE_RO . ']');
        $states = Ibge::listStates(baseUrl: 'https://api.example');
        self::assertSame(['RO', 'SP'], array_map(static fn($s): string => $s->uf, $states));
        self::assertSame('35', $states[1]->ibgeCode);
        self::assertSame('Norte', $states[0]->region->name);
        self::assertSame('SE', $states[1]->region->code);
    }

    public function testStatesWithTheDefaultBaseUrl(): void
    {
        $seen = '';
        Http::$transport = static function (string $url) use (&$seen): Reply {
            $seen = $url;

            return new Reply(200, '[]', null);
        };
        self::assertSame([], Ibge::listStates(userAgent: 'x/1'));
        self::assertSame('https://servicodados.ibge.gov.br/api/v1/localidades/estados', $seen);
    }

    public function testRegionsAreSortedByCode(): void
    {
        $this->answer('[{"id":3,"sigla":"SE","nome":"Sudeste"},{"id":1,"sigla":"N","nome":"Norte"}]');
        self::assertSame(['N', 'SE'], array_map(static fn($r): string => $r->code, Ibge::listRegions(baseUrl: 'https://api.example')));
    }

    public function testMunicipalitiesOfAUfAreSortedByCode(): void
    {
        $this->answer('[{"id":1505304,"nome":"Abaetetuba","regiao-imediata":{"regiao-intermediaria":{"UF":{"sigla":"PA"}}}},' . self::MUNICIPALITY_BELEM . ']');
        $municipalities = Ibge::listMunicipalities(' pa ', baseUrl: 'https://api.example');
        self::assertSame(['1501402', '1505304'], array_map(static fn($m): string => $m->ibgeCode, $municipalities));
        self::assertSame('PA', $municipalities[0]->uf);
    }

    public function testOneMunicipalityOrNullForTheEmptyAnswer(): void
    {
        $this->answer(self::MUNICIPALITY_BELEM);
        $municipality = Ibge::getMunicipality('1501402', baseUrl: 'https://api.example');
        self::assertSame('Belém', $municipality?->name);
        $this->answer('[]');
        self::assertNull(Ibge::getMunicipality('1501402', baseUrl: 'https://api.example'));
    }

    public function testOneCnaeSubclassWithItsObservations(): void
    {
        $this->answer('{"id":"1234567","descricao":"Cultivo de café","classe":{"id":"01"},"observacoes":["a","b"]}');
        $cnae = self::cnae();
        self::assertSame('1234567', $cnae->code);
        self::assertSame(['a', 'b'], $cnae->observations);
        $this->answer('{"id":1234567,"descricao":"x","classe":{"id":12},"observacoes":[]}');
        self::assertSame([], self::cnae()->observations);
    }

    private static function cnae(): CnaeSubclass
    {
        return Ibge::getCnae('1234567', baseUrl: 'https://api.example') ?? self::fail('no cnae');
    }

    /** @return iterable<string, array{string, string}> */
    public static function badShapes(): iterable
    {
        yield 'list not an array' => ['listStates', '{}'];
        yield 'state not an object' => ['listStates', '[5]'];
        yield 'state without a region' => ['listStates', '[{"id":11,"sigla":"RO","nome":"Rondônia"}]'];
        yield 'state with a number as a name' => ['listStates', '[{"id":11,"sigla":5,"nome":"x","regiao":{"id":1,"sigla":"N","nome":"Norte"}}]'];
        yield 'region without an id' => ['listRegions', '[{"sigla":"N","nome":"Norte"}]'];
        yield 'municipality without its UF' => ['listMunicipalities', '[{"id":1,"nome":"x","regiao-imediata":{}}]'];
        yield 'municipality answer a number' => ['getMunicipality', '5'];
        yield 'cnae without observations as a list' => ['getCnae', '{"id":1,"descricao":"x","classe":{"id":1},"observacoes":"x"}'];
        yield 'cnae observation not text' => ['getCnae', '{"id":1,"descricao":"x","classe":{"id":1},"observacoes":[5]}'];
    }

    #[\PHPUnit\Framework\Attributes\DataProvider('badShapes')]
    public function testAnUnknownShapeIsUpstream(string $reader, string $body): void
    {
        $this->answer($body);
        try {
            match ($reader) {
                'listStates' => Ibge::listStates(baseUrl: 'https://api.example'),
                'listRegions' => Ibge::listRegions(baseUrl: 'https://api.example'),
                'listMunicipalities' => Ibge::listMunicipalities('PA', baseUrl: 'https://api.example'),
                'getMunicipality' => Ibge::getMunicipality('1501402', baseUrl: 'https://api.example'),
                'getCnae' => Ibge::getCnae('1234567', baseUrl: 'https://api.example'),
                default => self::fail('unknown reader'),
            };
            self::fail('expected upstream');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame(ApiErrorKind::Upstream, $e->kind);
        }
    }

    private function answer(string $body): void
    {
        Http::$transport = static fn(string $url, Client $client): Reply => new Reply(200, $body, null);
    }
}
