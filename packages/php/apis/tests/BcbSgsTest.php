<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BcbSgs;
use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\Internal\Client;
use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Reply;
use PHPUnit\Framework\TestCase;

/** bcbSgs.getSeries with the transport seam: the checks before a request, the windows and the reply shapes. */
final class BcbSgsTest extends TestCase
{
    protected function tearDown(): void
    {
        Http::$transport = null;
    }

    public function testCodeAndDatesAreCheckedBeforeAnyRequest(): void
    {
        Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbSgs::getSeries(0, '2020-01-01', '2020-01-02', baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbSgs::getSeries('1', '2020-01-01', '2020-01-02', baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbSgs::getSeries(9007199254740992, '2020-01-01', '2020-01-02', baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbSgs::getSeries(1, '2020-03-01', '2020-02-01', baseUrl: 'https://x.example'));
        $this->expectKind(ApiErrorKind::InvalidInput, fn() => BcbSgs::getSeries(1, '2020-02-30', '2020-03-01', baseUrl: 'https://x.example'));
    }

    public function testSelicIsSeriesElevenWithItsOwnFunctionName(): void
    {
        $seen = '';
        Http::$transport = static function (string $url) use (&$seen): Reply {
            $seen = $url;

            return new Reply(200, '[{"data":"02/01/2020","valor":"0.04"},{"data":"01/01/2020","valor":"0.05"}]', null);
        };
        $points = BcbSgs::selic('2020-01-01', '2020-01-02', baseUrl: 'https://api.example');
        self::assertStringContainsString('/dados/serie/bcdata.sgs.11/dados?formato=json&dataInicial=01/01/2020&dataFinal=02/01/2020', $seen);
        self::assertSame(['2020-01-01', '2020-01-02'], array_map(static fn($p): string => $p->date, $points));
        self::assertSame(['0.05', '0.04'], array_map(static fn($p): string => $p->value, $points));
        $this->answer('{"erro":{"mensagem":"sem dados"}}', 404);
        self::assertSame([], BcbSgs::selic('2020-01-01', '2020-01-01', baseUrl: 'https://api.example'));
        try {
            BcbSgs::selic('2020-03-01', '2020-02-01', baseUrl: 'https://api.example');
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame([ApiErrorKind::InvalidArgument, 'bcbSgs.selic', 'startDate'], [$e->kind, $e->function, $e->field]);
        }
        $this->expectKind(ApiErrorKind::InvalidInput, fn() => BcbSgs::selic('2020-02-30', '2020-03-01', baseUrl: 'https://api.example'));
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BcbSgs::selic('2020-01-01', '2020-01-02', timeout: 0));
    }

    public function testIpcaIsSeries433WithItsOwnFunctionName(): void
    {
        $seen = '';
        Http::$transport = static function (string $url) use (&$seen): Reply {
            $seen = $url;

            return new Reply(200, '[{"data":"01/01/2020","valor":"0.25"}]', null);
        };
        $points = BcbSgs::ipca('2020-01-01', '2020-01-31', baseUrl: 'https://api.example');
        self::assertStringContainsString('/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2020&dataFinal=31/01/2020', $seen);
        self::assertSame([['2020-01-01', '0.25']], array_map(static fn($p): array => [$p->date, $p->value], $points));
        $this->expectKind(ApiErrorKind::InvalidInput, fn() => BcbSgs::ipca('2020-02-30', '2020-03-01', baseUrl: 'https://api.example'));
        try {
            BcbSgs::ipca('2020-03-01', '2020-02-01', baseUrl: 'https://api.example');
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame([ApiErrorKind::InvalidArgument, 'bcbSgs.ipca', 'startDate'], [$e->kind, $e->function, $e->field]);
        }
    }

    public function testCdiIsSeries12WithItsOwnFunctionName(): void
    {
        $seen = '';
        Http::$transport = static function (string $url) use (&$seen): Reply {
            $seen = $url;

            return new Reply(200, '[{"data":"02/01/2020","valor":"0.034"}]', null);
        };
        $points = BcbSgs::cdi('2020-01-01', '2020-01-02', baseUrl: 'https://api.example');
        self::assertStringContainsString('/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial=01/01/2020&dataFinal=02/01/2020', $seen);
        self::assertSame([['2020-01-02', '0.034']], array_map(static fn($p): array => [$p->date, $p->value], $points));
        $this->expectKind(ApiErrorKind::InvalidInput, fn() => BcbSgs::cdi('2020-02-30', '2020-03-01', baseUrl: 'https://api.example'));
        try {
            BcbSgs::cdi('2020-03-01', '2020-02-01', baseUrl: 'https://api.example');
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame([ApiErrorKind::InvalidArgument, 'bcbSgs.cdi', 'startDate'], [$e->kind, $e->function, $e->field]);
        }
    }

    public function testOneWindowReadsItsPointsInDateOrder(): void
    {
        $this->answer('[{"data":"02/01/2020","valor":"1.5"},{"data":"01/01/2020","valor":"-2"}]');
        $points = BcbSgs::getSeries(1, '2020-01-01', '2020-01-02', baseUrl: 'https://api.example');
        self::assertSame(['2020-01-01', '2020-01-02'], array_map(static fn($p): string => $p->date, $points));
        self::assertSame(['-2', '1.5'], array_map(static fn($p): string => $p->value, $points));
    }

    public function testEachTenYearWindowIsAskedOnce(): void
    {
        $asked = [];
        Http::$transport = static function (string $url) use (&$asked): Reply {
            $asked[] = $url;

            return new Reply(200, '[]', null);
        };
        self::assertSame([], BcbSgs::getSeries(1, '2000-01-01', '2025-01-01', baseUrl: 'https://api.example'));
        self::assertCount(3, $asked);
        self::assertStringContainsString('dataInicial=01/01/2000&dataFinal=31/12/2009', $asked[0]);
    }

    public function testDefaultBaseUrlIsTheBcb(): void
    {
        $seen = '';
        Http::$transport = static function (string $url, Client $client) use (&$seen): Reply {
            $seen = $url;

            return new Reply(200, '[]', null);
        };
        BcbSgs::getSeries(1, '2020-01-01', '2020-01-01', userAgent: 'x/1');
        self::assertStringStartsWith('https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados', $seen);
    }

    public function testA404IsNoPointsWhenItCarriesAnErrorElseNotFound(): void
    {
        $this->answer('{"erro":{"mensagem":"sem dados"}}', 404);
        self::assertSame([], BcbSgs::getSeries(1, '2020-01-01', '2020-01-01', baseUrl: 'https://api.example'));
        $this->answer('{}', 404);
        $this->expectKind(ApiErrorKind::NotFound, fn() => BcbSgs::getSeries(1, '2020-01-01', '2020-01-01', baseUrl: 'https://api.example'));
        $this->answer('', 404);
        $this->expectKind(ApiErrorKind::NotFound, fn() => BcbSgs::getSeries(1, '2020-01-01', '2020-01-01', baseUrl: 'https://api.example'));
    }

    /** Only an object in `erro` means no values (bcbSgs.R6): a list there, or text, is not_found (R7). */
    public function testA404ErrorMustBeAnObjectToMeanNoPoints(): void
    {
        $this->answer('{"erro":{"detalhe":"Value(s) not found"}}', 404);
        self::assertSame([], BcbSgs::getSeries(1, '2020-01-01', '2020-01-01', baseUrl: 'https://api.example'));
        $this->answer('{"erro":[]}', 404);
        $this->expectKind(ApiErrorKind::NotFound, fn() => BcbSgs::getSeries(1, '2020-01-01', '2020-01-01', baseUrl: 'https://api.example'));
        $this->answer('{"erro":"sem dados"}', 404);
        $this->expectKind(ApiErrorKind::NotFound, fn() => BcbSgs::getSeries(1, '2020-01-01', '2020-01-01', baseUrl: 'https://api.example'));
    }

    /** @return iterable<string, array{string}> */
    public static function badShapes(): iterable
    {
        yield 'not a list' => ['{}'];
        yield 'item not an object' => ['[5]'];
        yield 'data not dd/MM/yyyy' => ['[{"data":"2020-01-01","valor":"1"}]'];
        yield 'data not a day' => ['[{"data":"31/02/2020","valor":"1"}]'];
        yield 'valor not decimal' => ['[{"data":"01/01/2020","valor":"x"}]'];
        yield 'valor missing' => ['[{"data":"01/01/2020"}]'];
        yield 'data missing' => ['[{"valor":"1"}]'];
    }

    #[\PHPUnit\Framework\Attributes\DataProvider('badShapes')]
    public function testAnUnknownReplyShapeIsUpstream(string $body): void
    {
        $this->answer($body);
        $this->expectKind(ApiErrorKind::Upstream, fn() => BcbSgs::getSeries(1, '2020-01-01', '2020-01-01', baseUrl: 'https://api.example'));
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
