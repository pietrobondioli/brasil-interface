<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BcbPtax;
use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\Internal\Client;
use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Reply;
use PHPUnit\Framework\TestCase;

/** bcbPtax.getRate with the transport seam: the checks before a request, the closing bulletin and the reply shapes. */
final class BcbPtaxTest extends TestCase
{
    private const BULLETIN = '{"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"2024-03-15 13:09:00.000","cotacaoCompra":4.9931,"cotacaoVenda":4.9937}';

    protected function tearDown(): void
    {
        Http::$transport = null;
    }

    public function testCurrencyAndDateAreCheckedBeforeAnyRequest(): void
    {
        Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbPtax::getRate('US', '2024-03-15', baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbPtax::getRate('US1', '2024-03-15', baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbPtax::getRate("\u{FEFF}USD", '2024-03-15', baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbPtax::getRate(str_repeat('A', 257), '2024-03-15', baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidInput, fn() => BcbPtax::getRate("\xED\xA0\x80USD", '2024-03-15', baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidInput, fn() => BcbPtax::getRate('USD', '2024-02-30', baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbPtax::getRate('USD', '2024-03-15', timeout: 0));
    }

    public function testTheCapCountsBeforeTheTrim(): void
    {
        Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        // 254 spaces and USD: 257 code points before the trim (C-NORM-8), so over the cap whatever the trimmed text is.
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbPtax::getRate(\str_repeat(' ', 254) . 'USD', '2024-03-15', baseUrl: 'https://x.example'));
    }

    public function testTheCurrencyIsTrimmedAndUpperCased(): void
    {
        $this->answer('{"value":[' . self::BULLETIN . ']}');
        $rate = BcbPtax::getRate(" usd\n", '2024-03-15', baseUrl: 'https://olinda.example');
        self::assertSame('USD', $rate?->currency);
    }

    public function testTheClosingBulletinIsReadWithItsDecimalsAsText(): void
    {
        $this->answer('{"value":[' . self::BULLETIN . ']}');
        $rate = BcbPtax::getRate('USD', '2024-03-15', baseUrl: 'https://olinda.example');
        self::assertNotNull($rate);
        self::assertSame(['2024-03-15', 'USD', '4.9931', '4.9937'], [$rate->date, $rate->currency, $rate->buy, $rate->sell]);
    }

    public function testTrailingZerosAndThePointGoFromTheDecimals(): void
    {
        $this->answer('{"value":[{"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"x","cotacaoCompra":13.50,"cotacaoVenda":13.0}]}');
        $rate = BcbPtax::getRate('USD', '2024-03-15', baseUrl: 'https://olinda.example');
        self::assertSame(['13.5', '13'], [$rate?->buy, $rate?->sell]);
    }

    public function testTheLatestClosingBulletinWins(): void
    {
        $later = '{"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"2024-03-15 13:10:00.000","cotacaoCompra":5,"cotacaoVenda":5}';
        $earlier = '{"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"2024-03-15 12:00:00.000","cotacaoCompra":1,"cotacaoVenda":1}';
        $intraday = '{"tipoBoletim":"Abertura PTAX","dataHoraCotacao":"2024-03-15 23:00:00.000","cotacaoCompra":9,"cotacaoVenda":9}';
        $this->answer('{"value":[' . $earlier . ',' . $intraday . ',' . $later . ',' . self::BULLETIN . ']}');
        $rate = BcbPtax::getRate('USD', '2024-03-15', baseUrl: 'https://olinda.example');
        self::assertSame('5', $rate?->buy);
        $this->answer('{"value":[' . self::BULLETIN . ',' . $earlier . ']}');
        $rate = BcbPtax::getRate('USD', '2024-03-15', baseUrl: 'https://olinda.example');
        self::assertSame('4.9931', $rate?->buy);
    }

    public function testADayWithNoClosingBulletinIsNone(): void
    {
        $this->answer('{"value":[]}');
        self::assertNull(BcbPtax::getRate('USD', '2024-03-16', baseUrl: 'https://olinda.example'));
        $this->answer('{"value":[{"tipoBoletim":"Abertura PTAX","dataHoraCotacao":"x","cotacaoCompra":1,"cotacaoVenda":1}]}');
        self::assertNull(BcbPtax::getRate('USD', '2024-03-16', baseUrl: 'https://olinda.example'));
    }

    public function testTheRequestIsMonthFirstAndUsesTheDefaultBaseUrl(): void
    {
        $seen = '';
        Http::$transport = static function (string $url, Client $client) use (&$seen): Reply {
            $seen = $url;

            return new Reply(200, '{"value":[]}', null);
        };
        BcbPtax::getRate('USD', '2024-03-15', userAgent: 'x/1');
        self::assertSame(
            "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)?@moeda='USD'&@dataCotacao='03-15-2024'&\$format=json",
            $seen,
        );
    }

    /** @return iterable<string, array{string}> */
    public static function badShapes(): iterable
    {
        yield 'not an object' => ['[]'];
        yield 'value not a list' => ['{"value":5}'];
        yield 'value missing' => ['{}'];
        yield 'row not an object' => ['{"value":[5]}'];
        yield 'tipoBoletim missing' => ['{"value":[{"dataHoraCotacao":"x","cotacaoCompra":1,"cotacaoVenda":1}]}'];
        yield 'dataHoraCotacao missing' => ['{"value":[{"tipoBoletim":"Abertura PTAX","cotacaoCompra":1,"cotacaoVenda":1}]}'];
        yield 'buy missing' => ['{"value":[{"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"x","cotacaoVenda":1}]}'];
        yield 'sell not a number' => ['{"value":[{"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"x","cotacaoCompra":1,"cotacaoVenda":"1"}]}'];
        yield 'buy with an exponent' => ['{"value":[{"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"x","cotacaoCompra":1e3,"cotacaoVenda":1}]}'];
    }

    #[\PHPUnit\Framework\Attributes\DataProvider('badShapes')]
    public function testAnUnknownReplyShapeIsUpstream(string $body): void
    {
        $this->answer($body);
        $this->expectKind(ApiErrorKind::Upstream, fn() => BcbPtax::getRate('USD', '2024-03-15', baseUrl: 'https://olinda.example'));
    }

    public function testStatusesMapToTheirKinds(): void
    {
        $this->answer('', 404);
        $this->expectKind(ApiErrorKind::NotFound, fn() => BcbPtax::getRate('USD', '2024-03-15', baseUrl: 'https://olinda.example'));
        $this->answer('', 500);
        $this->expectKind(ApiErrorKind::Upstream, fn() => BcbPtax::getRate('USD', '2024-03-15', baseUrl: 'https://olinda.example'));
        $this->answer('', 429);
        $this->expectKind(ApiErrorKind::RateLimited, fn() => BcbPtax::getRate('USD', '2024-03-15', baseUrl: 'https://olinda.example'));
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
