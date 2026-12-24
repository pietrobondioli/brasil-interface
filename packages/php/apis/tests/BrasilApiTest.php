<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BrasilApi;
use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\Internal\Client;
use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Reply;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

/** brasilApi with the transport seam: the checks before a request, the reply shapes, the sorts and the nulls. */
final class BrasilApiTest extends TestCase
{
    private const BASE = 'https://brasilapi.example';

    protected function tearDown(): void
    {
        Http::$transport = null;
    }

    /** @return iterable<string, array{\Closure}> */
    public static function badArguments(): iterable
    {
        yield 'cnpj with a letter' => [fn() => BrasilApi::cnpj('0000000000A100', baseUrl: self::BASE)];
        yield 'cnpj of 13 digits' => [fn() => BrasilApi::cnpj('1234567890123', baseUrl: self::BASE)];
        yield 'ddd of one digit' => [fn() => BrasilApi::ddd('1', baseUrl: self::BASE)];
        yield 'isbn of five characters' => [fn() => BrasilApi::isbn('12345', baseUrl: self::BASE)];
        yield 'ncm of four digits' => [fn() => BrasilApi::ncm('1234', baseUrl: self::BASE)];
        yield 'year before 1900' => [fn() => BrasilApi::holidays(1899, baseUrl: self::BASE)];
        yield 'year after 2199' => [fn() => BrasilApi::holidays(2200, baseUrl: self::BASE)];
        yield 'year as text' => [fn() => BrasilApi::holidays('2026', baseUrl: self::BASE)];
        yield 'city id zero' => [fn() => BrasilApi::cptec(0, baseUrl: self::BASE)];
        yield 'city id as text' => [fn() => BrasilApi::cptec('244', baseUrl: self::BASE)];
        yield 'city id above 2^53 - 1' => [fn() => BrasilApi::cptec(9007199254740992, baseUrl: self::BASE)];
        yield 'domain not under .br' => [fn() => BrasilApi::registroBrAvailability('exemplo.com', baseUrl: self::BASE)];
        yield 'domain with an empty label' => [fn() => BrasilApi::registroBrAvailability('a..br', baseUrl: self::BASE)];
        yield 'domain over 253 characters' => [fn() => BrasilApi::registroBrAvailability(str_repeat('a', 251) . '.br', baseUrl: self::BASE)];
        yield 'timeout of zero' => [fn() => BrasilApi::banks(timeout: 0)];
    }

    #[DataProvider('badArguments')]
    public function testABadArgumentIsInvalidArgumentBeforeAnyRequest(\Closure $call): void
    {
        Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        $this->expectKind(ApiErrorKind::InvalidArgument, $call);
    }

    /**
     * One call of every function with every client option passed, and the same call with none.
     *
     * @return iterable<string, array{\Closure, \Closure}>
     */
    public static function calls(): iterable
    {
        yield 'cnpj' => [fn() => BrasilApi::cnpj('00344163000191', baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => BrasilApi::cnpj('00344163000191')];
        yield 'banks' => [fn() => BrasilApi::banks(baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => BrasilApi::banks()];
        yield 'ddd' => [fn() => BrasilApi::ddd('11', baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => BrasilApi::ddd('11')];
        yield 'holidays' => [fn() => BrasilApi::holidays(2026, baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => BrasilApi::holidays(2026)];
        yield 'fipe' => [fn() => BrasilApi::fipe(baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => BrasilApi::fipe()];
        yield 'isbn' => [fn() => BrasilApi::isbn('9788535902778', baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => BrasilApi::isbn('9788535902778')];
        yield 'ncm' => [fn() => BrasilApi::ncm('84713012', baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => BrasilApi::ncm('84713012')];
        yield 'pixParticipants' => [fn() => BrasilApi::pixParticipants(baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => BrasilApi::pixParticipants()];
        yield 'registroBrAvailability' => [fn() => BrasilApi::registroBrAvailability('a.com.br', baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => BrasilApi::registroBrAvailability('a.com.br')];
        yield 'rates' => [fn() => BrasilApi::rates(baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => BrasilApi::rates()];
        yield 'cptec' => [fn() => BrasilApi::cptec(244, baseUrl: self::BASE, timeout: 5, userAgent: 'x/1'), fn() => BrasilApi::cptec(244)];
    }

    /** Each function sends its request to the base and with the timeout and User-Agent it is given, or with the defaults. */
    #[DataProvider('calls')]
    public function testTheOptionsOfEveryFunctionReachTheRequest(\Closure $passed, \Closure $omitted): void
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
        self::assertStringStartsWith('https://brasilapi.com.br/', $second[0]);
        self::assertSame([10000, 'brasil-interface/0.1.0'], [$second[1], $second[2]]);
    }

    public function testTheCnpjKeepsItsDigitsAndTheDefaultBaseIsBrasilApi(): void
    {
        $seen = '';
        Http::$transport = static function (string $url) use (&$seen): Reply {
            $seen = $url;

            return new Reply(200, '{"cnpj":"00344163000191","razao_social":"BANCO","nome_fantasia":"","descricao_situacao_cadastral":"ATIVA","data_inicio_atividade":null,"municipio":"BRASILIA","uf":"DF","cep":"70073901"}', null);
        };
        $info = BrasilApi::cnpj('00.344.163/0001-91');
        self::assertSame('https://brasilapi.com.br/api/cnpj/v1/00344163000191', $seen);
        self::assertNull($info->openedOn);
        self::assertSame('', $info->tradeName);
    }

    public function testTheRefusedCnpjIsInvalidInputNamingItsFieldAndRule(): void
    {
        $this->answer('{}', 400);
        try {
            BrasilApi::cnpj('00000000000100', baseUrl: self::BASE);
            self::fail('expected invalid_input');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame([ApiErrorKind::InvalidInput, 'cnpj', 'brasilApi.R3'], [$e->kind, $e->field, $e->rule]);
        }
    }

    public function testTextThatIsNotValidUtf8IsInvalidInputBeforeAnyRequest(): void
    {
        Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        $cases = [
            ['cnpj', fn() => BrasilApi::cnpj("\xFF" . str_repeat('0', 13), baseUrl: self::BASE)],
            ['ddd', fn() => BrasilApi::ddd("\xC3", baseUrl: self::BASE)],
            ['domain', fn() => BrasilApi::registroBrAvailability("exemplo\x80.br", baseUrl: self::BASE)],
        ];
        foreach ($cases as [$field, $call]) {
            try {
                $call();
                self::fail("expected invalid_input for {$field}");
            } catch (BrasilInterfaceApiException $e) {
                self::assertSame([ApiErrorKind::InvalidInput, $field, 'C-NORM-1'], [$e->kind, $e->field, $e->rule]);
            }
        }
    }

    public function testTextThatIsTooLongAndNotValidUtf8IsInvalidArgument(): void
    {
        Http::$transport = static function (): never {
            self::fail('a request was made');
        };
        // C-NORM-8 runs before the UTF-8 check, so the length decides the kind in every client.
        $this->expectKind(ApiErrorKind::InvalidArgument, fn() => BrasilApi::ddd(str_repeat("\xFF", 300), baseUrl: self::BASE));
    }

    public function testA400WithNoRefusalIsUpstream(): void
    {
        $this->answer('{}', 400);
        $this->expectKind(ApiErrorKind::Upstream, fn() => BrasilApi::banks(baseUrl: self::BASE));
    }

    public function testBanksAreSortedByIspbAndTheCodeMayBeNull(): void
    {
        $this->answer('[{"ispb":"2","name":"B","code":null,"fullName":"B S.A."},{"ispb":"1","name":"A","code":1,"fullName":"A S.A."}]');
        $banks = BrasilApi::banks(baseUrl: self::BASE);
        self::assertSame(['1', '2'], array_map(static fn($b): string => $b->ispb, $banks));
        self::assertSame([1, null], array_map(static fn($b): ?int => $b->code, $banks));
    }

    public function testDddOfAnUnknownAreaIsNullAndAKnownOneListsItsCities(): void
    {
        $this->answer('{"message":"DDD nao encontrado"}', 404);
        self::assertNull(BrasilApi::ddd('10', baseUrl: self::BASE));
        $this->answer('{"state":"SP","cities":["Sao Paulo","Campinas"]}');
        $ddd = BrasilApi::ddd('11', baseUrl: self::BASE);
        self::assertSame(['Sao Paulo', 'Campinas'], $ddd?->cities);
    }

    public function testHolidaysAreSortedByDateThenName(): void
    {
        $this->answer('[{"date":"2026-09-07","name":"Z","type":"national"},{"date":"2026-09-07","name":"A","type":"national"},{"date":"2026-01-01","name":"M","type":"national"}]');
        $names = array_map(static fn($h): string => $h->name, BrasilApi::holidays(2026, baseUrl: self::BASE));
        self::assertSame(['M', 'A', 'Z'], $names);
    }

    public function testRatesKeepTheirDecimalFormAndAnIntegerValue(): void
    {
        $this->answer('[{"nome":"Selic","valor":13.75},{"nome":"CDI","valor":13}]');
        $values = array_map(static fn($r): string => "{$r->name}={$r->value}", BrasilApi::rates(baseUrl: self::BASE));
        self::assertSame(['CDI=13', 'Selic=13.75'], $values);
    }

    public function testRatesKeepTheDigitsTheReplySends(): void
    {
        $this->answer('[{"nome":"Tiny","valor":0.0000001},{"nome":"Whole","valor":13.50}]');
        $values = array_map(static fn($r): string => "{$r->name}={$r->value}", BrasilApi::rates(baseUrl: self::BASE));
        self::assertSame(['Tiny=0.0000001', 'Whole=13.5'], $values);
    }

    public function testALongRunOfZerosIsTrimmedAtTheEndOnly(): void
    {
        $zeros = \str_repeat('0', 100000);
        $this->answer('[{"nome":"Long","valor":2.' . $zeros . '},{"nome":"Digits","valor":2.' . $zeros . '1}]');
        $values = array_map(static fn($r): string => "{$r->name}={$r->value}", BrasilApi::rates(baseUrl: self::BASE));
        self::assertSame(['Digits=2.' . $zeros . '1', 'Long=2'], $values);
    }

    public function testAnUnclosedStringIsCopiedWholeInLinearTime(): void
    {
        $unclosed = '"' . \str_repeat('\\"', 100000);
        self::assertSame($unclosed, \BrasilInterface\Apis\Internal\Http::numbersAsText($unclosed, 'key'));
    }

    /** A number after a 100 KB string is still read as its text (PCRE error 6 on the old pattern, brasilApi.R18). */
    public function testANumberAfterA100KbStringIsReadAsItsText(): void
    {
        $text = \BrasilInterface\Apis\Internal\Http::numbersAsText('["' . \str_repeat('a', 102400) . '",1.5]', 'key');
        self::assertNotNull($text);
        self::assertStringEndsWith(',{"key":"1.5"}]', $text);
    }

    /** A number after 1 MiB of `\n` escapes is still read as its text (PCRE error 2 on the default backtrack limit). */
    public function testANumberAfterAMibOfEscapesIsReadAsItsText(): void
    {
        $text = \BrasilInterface\Apis\Internal\Http::numbersAsText('["' . \str_repeat('\\n', 524288) . '",2]', 'key');
        self::assertNotNull($text);
        self::assertStringEndsWith(',{"key":"2"}]', $text);
    }

    public function testTheIsbnCheckCharacterIsUpperCased(): void
    {
        $seen = '';
        Http::$transport = static function (string $url, Client $client) use (&$seen): Reply {
            $seen = $url;

            return new Reply(200, '{"isbn":"9788535902778","title":"T","subtitle":null,"authors":["A"],"publisher":null,"year":null}', null);
        };
        $book = BrasilApi::isbn('853590277x', baseUrl: self::BASE);
        self::assertStringEndsWith('/api/isbn/v1/853590277X', $seen);
        self::assertSame([null, null, null], [$book->subtitle, $book->publisher, $book->year]);
    }

    public function testTheNcmCodeLosesItsDotsAndAMissingCodeIsNull(): void
    {
        $this->answer('{"codigo":"8471.30.12","descricao":"Maquinas","data_inicio":"1995-01-01","data_fim":"9999-12-31"}');
        self::assertSame('84713012', BrasilApi::ncm('8471.30.12', baseUrl: self::BASE)?->code);
        $this->answer('{"message":"NCM_CODE_NOT_FOUND"}', 404);
        self::assertNull(BrasilApi::ncm('85176231', baseUrl: self::BASE));
    }

    public function testRegistroBrAvailabilityLowersTheDomainAndReadsTheStatus(): void
    {
        $seen = '';
        Http::$transport = static function (string $url) use (&$seen): Reply {
            $seen = $url;

            return new Reply(200, '{"fqdn":"google.com.br","status":"REGISTERED"}', null);
        };
        $result = BrasilApi::registroBrAvailability(' GOOGLE.com.br ', baseUrl: self::BASE);
        self::assertStringEndsWith('/api/registrobr/v1/google.com.br', $seen);
        self::assertSame(['google.com.br', false], [$result->domain, $result->available]);
        $this->answer('{"fqdn":"a.com.br","status":"AVAILABLE"}');
        self::assertTrue(BrasilApi::registroBrAvailability('a.com.br', baseUrl: self::BASE)->available);
    }

    public function testCptecDaysKeepTheirOrderAndNullTemperatures(): void
    {
        $this->answer('{"cidade":"SAO PAULO","estado":"SP","atualizado_em":"2026-12-22","clima":[{"data":"2026-12-23","condicao_desc":"Chuva","min":null,"max":30},{"data":"2026-12-22","condicao_desc":"Sol","min":20,"max":null}]}');
        $forecast = BrasilApi::cptec(244, baseUrl: self::BASE);
        if ($forecast === null) {
            self::fail('expected a forecast');
        }
        self::assertSame(['2026-12-23', '2026-12-22'], array_map(static fn($d): string => $d->date, $forecast->days));
        self::assertSame([null, 20], array_map(static fn($d): ?int => $d->min, $forecast->days));
        $this->answer('{"message":"CITY_NOT_FOUND"}', 404);
        self::assertNull(BrasilApi::cptec(99999999, baseUrl: self::BASE));
    }

    public function testAFipeBrandListIsSortedByCode(): void
    {
        $this->answer('[{"valor":"2","nome":"B"},{"valor":"1","nome":"A"}]');
        self::assertSame(['1', '2'], array_map(static fn($b): string => $b->code, BrasilApi::fipe(baseUrl: self::BASE)));
    }

    public function testPixParticipantsAreSortedByIspb(): void
    {
        $this->answer('[{"ispb":"9","nome":"N","nome_reduzido":"n","modalidade_participacao":"D","tipo_participacao":"PSD","inicio_operacao":null},{"ispb":"1","nome":"M","nome_reduzido":"m","modalidade_participacao":"D","tipo_participacao":"PDM","inicio_operacao":"2020-01-01"}]');
        $list = BrasilApi::pixParticipants(baseUrl: self::BASE);
        self::assertSame(['1', '9'], array_map(static fn($p): string => $p->ispb, $list));
        self::assertSame(['2020-01-01', null], array_map(static fn($p): ?string => $p->startedOn, $list));
    }

    /** @return iterable<string, array{\Closure, string}> */
    public static function badReplies(): iterable
    {
        yield 'banks is not a list' => [fn() => BrasilApi::banks(baseUrl: self::BASE), '{}'];
        yield 'a bank is not an object' => [fn() => BrasilApi::banks(baseUrl: self::BASE), '[5]'];
        yield 'a bank code is text' => [fn() => BrasilApi::banks(baseUrl: self::BASE), '[{"ispb":"1","name":"A","code":"1","fullName":"A"}]'];
        yield 'a bank field is missing' => [fn() => BrasilApi::banks(baseUrl: self::BASE), '[{"ispb":"1","code":1,"fullName":"A"}]'];
        yield 'the ddd reply is a list' => [fn() => BrasilApi::ddd('11', baseUrl: self::BASE), '[]'];
        yield 'the ddd cities are text' => [fn() => BrasilApi::ddd('11', baseUrl: self::BASE), '{"state":"SP","cities":"x"}'];
        yield 'a ddd city is a number' => [fn() => BrasilApi::ddd('11', baseUrl: self::BASE), '{"state":"SP","cities":[1]}'];
        yield 'a rate is text' => [fn() => BrasilApi::rates(baseUrl: self::BASE), '[{"nome":"Selic","valor":"13.75"}]'];
        yield 'a rate has an exponent' => [fn() => BrasilApi::rates(baseUrl: self::BASE), '[{"nome":"Selic","valor":1e21}]'];
        yield 'a rate is an object with two keys' => [fn() => BrasilApi::rates(baseUrl: self::BASE), '[{"nome":"Selic","valor":{"a":1,"b":2}}]'];
        yield 'a rate is an object without its number key' => [fn() => BrasilApi::rates(baseUrl: self::BASE), '[{"nome":"Selic","valor":{"a":1}}]'];
        yield 'a rate is an object whose number key is a number' => [fn() => BrasilApi::rates(baseUrl: self::BASE), '[{"nome":"Selic","valor":{"\\u0001":1}}]'];
        yield 'a rate is text under a fixed number key' => [fn() => BrasilApi::rates(baseUrl: self::BASE), '[{"nome":"Selic","valor":{"\\u0001":"13.75"}}]'];
        yield 'a bank has no code key' => [fn() => BrasilApi::banks(baseUrl: self::BASE), '[{"ispb":"1","name":"A","fullName":"A"}]'];
        yield 'a bank code is past 2^53 - 1' => [fn() => BrasilApi::banks(baseUrl: self::BASE), '[{"ispb":"1","name":"A","code":9007199254740992,"fullName":"A"}]'];
        yield 'the forecast days are an object' => [fn() => BrasilApi::cptec(244, baseUrl: self::BASE), '{"cidade":"SP","estado":"SP","atualizado_em":"2026-12-22","clima":{}}'];
        yield 'a forecast min is text' => [fn() => BrasilApi::cptec(244, baseUrl: self::BASE), '{"cidade":"SP","estado":"SP","atualizado_em":"2026-12-22","clima":[{"data":"2026-12-22","condicao_desc":"Sol","min":"1","max":2}]}'];
        yield 'a cnpj trade name is a number' => [fn() => BrasilApi::cnpj('00344163000191', baseUrl: self::BASE), '{"cnpj":"x","razao_social":"x","nome_fantasia":5}'];
        yield 'a registro status is unknown' => [fn() => BrasilApi::registroBrAvailability('a.com.br', baseUrl: self::BASE), '{"fqdn":"a.com.br","status":"OTHER"}'];
        yield 'an isbn of 10 digits' => [fn() => BrasilApi::isbn('9788535902778', baseUrl: self::BASE), '{"isbn":"8535902775","title":"T","subtitle":null,"authors":["A"],"publisher":null,"year":null}'];
        yield 'an ncm code of 7 digits' => [fn() => BrasilApi::ncm('84713012', baseUrl: self::BASE), '{"codigo":"8471301","descricao":"D","data_inicio":"2000-01-01","data_fim":"9999-12-31"}'];
        yield 'a cnpj zip code of 7 digits' => [fn() => BrasilApi::cnpj('00344163000191', baseUrl: self::BASE), '{"cnpj":"00344163000191","razao_social":"x","nome_fantasia":"","descricao_situacao_cadastral":"ATIVA","data_inicio_atividade":null,"municipio":"B","uf":"DF","cep":"1234567"}'];
        yield 'a holiday is not an object' => [fn() => BrasilApi::holidays(2026, baseUrl: self::BASE), '[1]'];
        yield 'the reply is not JSON' => [fn() => BrasilApi::fipe(baseUrl: self::BASE), 'not json'];
    }

    #[DataProvider('badReplies')]
    public function testAnUnknownReplyShapeIsUpstream(\Closure $call, string $body): void
    {
        $this->answer($body);
        $this->expectKind(ApiErrorKind::Upstream, $call);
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
