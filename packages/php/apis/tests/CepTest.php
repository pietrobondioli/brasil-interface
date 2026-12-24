<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\Cep;
use BrasilInterface\Apis\Generated\Registry;
use BrasilInterface\Apis\Internal\Client;
use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Reply;
use BrasilInterface\Apis\Provider;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

/** cep with the transport seam: the provider, the CEP and search checks, the ViaCEP not-found reply and the reply shapes. */
final class CepTest extends TestCase
{
    private const BASE = 'https://cep.example';
    private const VIACEP_BODY = '{"cep":"01001-000","logradouro":"Praca da Se","complemento":"lado impar","bairro":"Se","localidade":"Sao Paulo","uf":"SP","ibge":"3550308"}';

    protected function tearDown(): void
    {
        Http::$transport = null;
    }

    /**
     * One call of each function with every client option passed, and the same call with none.
     *
     * @return iterable<string, array{\Closure, \Closure}>
     */
    public static function calls(): iterable
    {
        yield 'getAddressInfo' => [fn() => Cep::getAddressInfo('01001000', baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => Cep::getAddressInfo('01001000')];
        yield 'getInfoByAddress' => [fn() => Cep::getInfoByAddress('SP', 'Sao Paulo', 'Paulista', baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => Cep::getInfoByAddress('SP', 'Sao Paulo', 'Paulista')];
    }

    /** Each function sends its request to the base and with the timeout and User-Agent it is given, or with the defaults. */
    #[DataProvider('calls')]
    public function testTheOptionsReachTheRequest(\Closure $passed, \Closure $omitted): void
    {
        $seen = [];
        Http::$transport = static function (string $url, Client $client) use (&$seen): Reply {
            $seen[] = [$url, $client->timeoutMs, $client->userAgent];

            return new Reply(404, '{}', null);
        };
        foreach ([$passed, $omitted] as $call) {
            try {
                $call();
            } catch (BrasilInterfaceApiException $e) {
                self::assertSame(ApiErrorKind::NotFound, $e->kind);
            }
        }
        [$first, $second] = $seen;
        self::assertStringStartsWith(self::BASE . '/', $first[0]);
        self::assertSame([5000, 'x/1'], [$first[1], $first[2]]);
        self::assertStringStartsWith('https://viacep.com.br/', $second[0]);
        self::assertSame([10000, 'brasil-interface/0.1.0'], [$second[1], $second[2]]);
    }

    public function testTheDefaultProviderIsViaCepAndItsBaseFollowsTheProvider(): void
    {
        $seen = [];
        Http::$transport = static function (string $url, Client $client) use (&$seen): Reply {
            $seen[] = $url;
            $body = str_contains($url, 'brasilapi') ? '{"cep":"01001000","state":"SP","city":"Sao Paulo","neighborhood":"Se","street":"Praca da Se"}' : self::VIACEP_BODY;

            return new Reply(200, $body, null);
        };
        $address = Cep::getAddressInfo('01001-000');
        self::assertSame(['01001000', 'SP', 'Sao Paulo', 'Se', 'Praca da Se'], [$address?->cep, $address?->uf, $address?->city, $address?->neighborhood, $address?->street]);
        self::assertSame('SP', Cep::getAddressInfo('01001000', Provider::BrasilApi)?->uf);
        self::assertSame(['https://viacep.com.br/ws/01001000/json/', 'https://brasilapi.com.br/api/cep/v2/01001000'], $seen);
    }

    /** @return iterable<string, array{string}> */
    public static function separatedCeps(): iterable
    {
        yield 'with a hyphen and spaces' => [' 01310-100 '];
        yield 'with a dot' => ['01310.100'];
        yield 'with a space inside' => ['01310 100'];
    }

    #[DataProvider('separatedCeps')]
    public function testTheSeparatorsOfACepAreRemovedBeforeTheRequest(string $cep): void
    {
        $seen = '';
        Http::$transport = static function (string $url) use (&$seen): Reply {
            $seen = $url;

            return new Reply(200, '{"cep":"01310100","uf":"SP","localidade":"Sao Paulo","bairro":"","logradouro":""}', null);
        };
        self::assertSame('01310100', Cep::getAddressInfo($cep, baseUrl: self::BASE)?->cep);
        self::assertStringEndsWith('/ws/01310100/json/', $seen);
    }

    public function testACepThatIsNotEightDigitsIsInvalidInputBeforeAnyRequest(): void
    {
        Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        $this->expectKind(ApiErrorKind::InvalidInput, fn() => Cep::getAddressInfo('1310100', baseUrl: self::BASE));
    }

    public function testAnUnknownProviderNameIsInvalidArgumentNamingTheOption(): void
    {
        try {
            Registry::call('cep.getAddressInfo', ['01001000'], ['provider' => 'cepAberto']);
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame([ApiErrorKind::InvalidArgument, 'provider'], [$e->kind, $e->field]);
        }
    }

    public function testTextThatIsNotValidUtf8IsInvalidInputBeforeAnyRequest(): void
    {
        Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        foreach ([["S\xED\xA0\x80ao", 'Paulista', 'city'], ['Sao', "Paulista\x80", 'street']] as [$city, $street, $field]) {
            try {
                Cep::getInfoByAddress('SP', $city, $street, baseUrl: self::BASE);
                self::fail('expected invalid_input');
            } catch (BrasilInterfaceApiException $e) {
                self::assertSame([ApiErrorKind::InvalidInput, $field, 'C-NORM-1'], [$e->kind, $e->field, $e->rule]);
            }
        }
    }

    public function testATermOverTheCapIsInvalidInputNamingCep13BeforeAnyRequest(): void
    {
        Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        foreach ([[str_repeat('a', 257), 'Paulista', 'city'], ['Sao', str_repeat('a', 257), 'street']] as [$city, $street, $field]) {
            try {
                Cep::getInfoByAddress('SP', $city, $street, baseUrl: self::BASE);
                self::fail('expected invalid_input');
            } catch (BrasilInterfaceApiException $e) {
                self::assertSame([ApiErrorKind::InvalidInput, $field, 'cep.R13'], [$e->kind, $e->field, $e->rule]);
            }
        }
    }

    public function testACepThatIsNotValidUtf8IsInvalidInputBeforeAnyRequest(): void
    {
        Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        try {
            Cep::getAddressInfo("0131\x8000", baseUrl: self::BASE);
            self::fail('expected invalid_input');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame([ApiErrorKind::InvalidInput, 'cep', 'C-NORM-1'], [$e->kind, $e->field, $e->rule]);
        }
    }

    public function testAProviderOptionThatIsNotTextIsInvalidArgument(): void
    {
        try {
            Registry::call('cep.getAddressInfo', ['01001000'], ['provider' => 5]);
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame([ApiErrorKind::InvalidArgument, 'provider'], [$e->kind, $e->field]);
        }
    }

    public function testViaCepSaysNotFoundWithAnErroBodyAsTextOrAsABoolean(): void
    {
        $this->answer('{"erro":"true"}');
        self::assertNull(Cep::getAddressInfo('99999999', baseUrl: self::BASE));
        $this->answer('{"erro":true}');
        self::assertNull(Cep::getAddressInfo('99999999', baseUrl: self::BASE));
    }

    /** @return iterable<string, array{string}> */
    public static function badViaCepReplies(): iterable
    {
        yield 'an erro that is not true' => ['{"erro":"false"}'];
        yield 'a body that is a list' => ['[]'];
        yield 'a cep that is not eight digits' => ['{"cep":"1234","uf":"SP","localidade":"x","bairro":"","logradouro":""}'];
        yield 'a field is missing' => ['{"cep":"01001-000","uf":"SP","bairro":"","logradouro":""}'];
    }

    #[DataProvider('badViaCepReplies')]
    public function testAnUnknownViaCepReplyIsUpstream(string $body): void
    {
        $this->answer($body);
        $this->expectKind(ApiErrorKind::Upstream, fn() => Cep::getAddressInfo('01001000', baseUrl: self::BASE));
    }

    public function testBrasilApiNotFoundIsNullAndBadReplyIsUpstream(): void
    {
        $provider = Provider::BrasilApi;
        $this->answer('{"errors":[]}', 404);
        self::assertNull(Cep::getAddressInfo('99999990', $provider, baseUrl: self::BASE));
        $this->answer('{"cep":"1","state":"SP","city":"x","neighborhood":"","street":""}');
        $this->expectKind(ApiErrorKind::Upstream, fn() => Cep::getAddressInfo('01001000', $provider, baseUrl: self::BASE));
        $this->answer('{"cep":"01001000","city":"x","neighborhood":"","street":""}');
        $this->expectKind(ApiErrorKind::Upstream, fn() => Cep::getAddressInfo('01001000', $provider, baseUrl: self::BASE));
    }

    public function testASearchCountsCharactersNotBytes(): void
    {
        $seen = '';
        Http::$transport = static function (string $url) use (&$seen): Reply {
            $seen = $url;

            return new Reply(200, '[]', null);
        };
        self::assertSame([], Cep::getInfoByAddress('SP', 'São', 'Paulista', baseUrl: self::BASE));
        self::assertStringContainsString('/ws/SP/S%C3%A3o/Paulista/json/', $seen);
        $this->expectKind(ApiErrorKind::InvalidInput, fn() => Cep::getInfoByAddress('SP', 'Sã', 'Paulista', baseUrl: self::BASE));
    }

    public function testASearchReplyMustBeAListOfAddresses(): void
    {
        $this->answer('{}');
        $this->expectKind(ApiErrorKind::Upstream, fn() => Cep::getInfoByAddress('SP', 'Sao Paulo', 'Paulista', baseUrl: self::BASE));
        $this->answer('[5]');
        $this->expectKind(ApiErrorKind::Upstream, fn() => Cep::getInfoByAddress('SP', 'Sao Paulo', 'Paulista', baseUrl: self::BASE));
        $this->answer('[' . self::VIACEP_BODY . ']');
        self::assertSame(['01001000'], array_map(static fn($a): string => $a->cep, Cep::getInfoByAddress('SP', 'Sao Paulo', 'Paulista', baseUrl: self::BASE)));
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
