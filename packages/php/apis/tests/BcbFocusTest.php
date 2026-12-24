<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BcbFocus;
use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Reply;
use PHPUnit\Framework\TestCase;

/** bcbFocus.getExpectations with the transport seam: the checks before a request, the rows and the reply shapes. */
final class BcbFocusTest extends TestCase
{
    private const ROW = '{"Indicador":"IPCA","IndicadorDetalhe":"Taxa","Data":"2026-12-18","DataReferencia":"2030","Media":3.8708,"Mediana":4.3,"DesvioPadrao":0.5804,"Minimo":3,"Maximo":6.78,"numeroRespondentes":118,"baseCalculo":0}';

    protected function tearDown(): void
    {
        Http::$transport = null;
    }

    public function testTheIndicatorIsCheckedBeforeAnyRequest(): void
    {
        Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbFocus::getExpectations('  ', baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbFocus::getExpectations(str_repeat('A', 257), baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidInput, fn() => BcbFocus::getExpectations("\xED\xA0\x80IPCA", baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbFocus::getExpectations('IPCA', timeout: 0));
    }

    public function testTheIndicatorIsTrimmedAndQuotedAsAnODataLiteral(): void
    {
        $seen = '';
        Http::$transport = static function (string $url) use (&$seen): Reply {
            $seen = $url;

            return new Reply(200, '{"value":[]}', null);
        };
        BcbFocus::getExpectations(" IPCA'X é ", baseUrl: 'https://olinda.example');
        self::assertSame(
            'https://olinda.example/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?$filter=Indicador%20eq%20%27IPCA%27%27X%20%C3%A9%27&$orderby=Data%20desc,DataReferencia%20desc&$format=json',
            $seen,
        );
    }

    public function testEveryRowIsReadInServiceOrder(): void
    {
        $this->answer('{"value":[' . self::ROW . ',' . str_replace('"2026-12-18"', '"2026-12-11"', self::ROW) . ']}');
        $rows = BcbFocus::getExpectations('IPCA', baseUrl: 'https://olinda.example');
        self::assertSame(['2026-12-18', '2026-12-11'], array_map(static fn($r): string => $r->surveyDate, $rows));
        $row = $rows[0];
        self::assertSame(['IPCA', 'Taxa', '2030', '3.8708', '4.3', '0.5804', '3', '6.78', 118, 0], [
            $row->indicator, $row->detail, $row->referenceYear, $row->mean, $row->median, $row->standardDeviation, $row->min, $row->max, $row->respondents, $row->baseCount,
        ]);
    }

    public function testTrailingZerosAndThePointGoFromTheDecimals(): void
    {
        $this->answer('{"value":[' . str_replace('"Media":3.8708', '"Media":13.50', str_replace('"Mediana":4.3', '"Mediana":13.0', self::ROW)) . ']}');
        $row = BcbFocus::getExpectations('IPCA', baseUrl: 'https://olinda.example')[0];
        self::assertSame(['13.5', '13'], [$row->mean, $row->median]);
    }

    public function testNullOptionalFieldsAreNoneAndAMissingKeyIsUpstream(): void
    {
        $nulls = str_replace(['"IndicadorDetalhe":"Taxa"', '"Minimo":3', '"Maximo":6.78', '"numeroRespondentes":118'], ['"IndicadorDetalhe":null', '"Minimo":null', '"Maximo":null', '"numeroRespondentes":null'], self::ROW);
        $this->answer('{"value":[' . $nulls . ']}');
        $row = BcbFocus::getExpectations('IPCA', baseUrl: 'https://olinda.example')[0];
        self::assertSame([null, null, null, null], [$row->detail, $row->min, $row->max, $row->respondents]);
    }

    /** @return iterable<string, array{string}> */
    public static function badRows(): iterable
    {
        yield 'row not an object' => ['"x"'];
        yield 'Data not an ISO date' => ['{"Indicador":"IPCA"}'];
        yield 'Data not a real day' => [str_replace('"2026-12-18"', '"2026-02-30"', self::ROW)];
        yield 'IndicadorDetalhe missing' => [str_replace('"IndicadorDetalhe":"Taxa",', '', self::ROW)];
        yield 'Minimo missing' => [str_replace('"Minimo":3,', '', self::ROW)];
        yield 'Maximo missing' => [str_replace(',"Maximo":6.78', '', self::ROW)];
        yield 'numeroRespondentes missing' => [str_replace(',"numeroRespondentes":118', '', self::ROW)];
        yield 'baseCalculo missing' => [str_replace(',"baseCalculo":0', '', self::ROW)];
        yield 'mean with an exponent' => [str_replace('"Media":3.8708', '"Media":1e3', self::ROW)];
        yield 'mean as text' => [str_replace('"Media":3.8708', '"Media":"3.8"', self::ROW)];
        yield 'baseCalculo with a fraction' => [str_replace('"baseCalculo":0', '"baseCalculo":16.5', self::ROW)];
        yield 'baseCalculo with an exponent' => [str_replace('"baseCalculo":0', '"baseCalculo":1e3', self::ROW)];
        yield 'baseCalculo as text' => [str_replace('"baseCalculo":0', '"baseCalculo":"0"', self::ROW)];
        yield 'baseCalculo as an object' => [str_replace('"baseCalculo":0', '"baseCalculo":{"x":1}', self::ROW)];
        yield 'baseCalculo as an object of two keys' => [str_replace('"baseCalculo":0', '"baseCalculo":{"x":1,"y":2}', self::ROW)];
        yield 'respondents with a point' => [str_replace('"numeroRespondentes":118', '"numeroRespondentes":1.5', self::ROW)];
    }

    #[\PHPUnit\Framework\Attributes\DataProvider('badRows')]
    public function testAnUnknownRowShapeIsUpstream(string $row): void
    {
        $this->answer('{"value":[' . $row . ']}');
        $this->expectKind(ApiErrorKind::Upstream, fn() => BcbFocus::getExpectations('IPCA', baseUrl: 'https://olinda.example'));
    }

    /** @return iterable<string, array{string}> */
    public static function badBodies(): iterable
    {
        yield 'not an object' => ['[]'];
        yield 'value not a list' => ['{"value":{}}'];
        yield 'value missing' => ['{}'];
    }

    #[\PHPUnit\Framework\Attributes\DataProvider('badBodies')]
    public function testAnUnknownReplyBodyIsUpstream(string $body): void
    {
        $this->answer($body);
        $this->expectKind(ApiErrorKind::Upstream, fn() => BcbFocus::getExpectations('IPCA', baseUrl: 'https://olinda.example'));
    }

    public function testAnEmptyListIsNoRows(): void
    {
        $this->answer('{"value":[]}');
        self::assertSame([], BcbFocus::getExpectations('XYZ', baseUrl: 'https://olinda.example'));
    }

    public function testStatusesMapToTheirKinds(): void
    {
        $this->answer('', 404);
        $this->expectKind(ApiErrorKind::NotFound, fn() => BcbFocus::getExpectations('IPCA', baseUrl: 'https://olinda.example'));
        $this->answer('{"mensagem":"x"}', 400);
        $this->expectKind(ApiErrorKind::Upstream, fn() => BcbFocus::getExpectations('IPCA', baseUrl: 'https://olinda.example'));
        $this->answer('', 429);
        $this->expectKind(ApiErrorKind::RateLimited, fn() => BcbFocus::getExpectations('IPCA', baseUrl: 'https://olinda.example'));
    }

    private function answer(string $body, int $status = 200): void
    {
        Http::$transport = static fn(): Reply => new Reply($status, $body, null);
    }

    private function expectKind(ApiErrorKind $kind, \Closure $call): void
    {
        try {
            $call();
            self::fail("expected {$kind->value}");
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame($kind, $e->kind);
        }
    }
}
