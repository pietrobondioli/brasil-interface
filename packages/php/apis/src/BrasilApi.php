<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Item;
use BrasilInterface\Apis\Internal\Refusal;
use BrasilInterface\Apis\Internal\Text;

/** BrasilAPI: Brazilian public data behind one API (brasilApi.R1 to brasilApi.R20). Each function is one GET. */
final class BrasilApi
{
    private const BASE_URL = 'https://brasilapi.com.br';
    private const CNPJ_SEPARATORS = '/[.\/ -]/';
    private const ISBN_SEPARATORS = '/[ -]/';
    private const NCM_SEPARATORS = '/\./';
    private const DIGITS_2 = '/\A[0-9]{2}\z/';
    private const DIGITS_8 = '/\A[0-9]{8}\z/';
    private const DIGITS_14 = '/\A[0-9]{14}\z/';
    private const ISBN = '/\A(?:[0-9]{9}[0-9X]|[0-9]{13})\z/i';
    private const DOMAIN = '/\A(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+br\z/';
    private const DOMAIN_LONGEST = 253;
    private const YEAR_FIRST = 1900;
    private const YEAR_LAST = 2199;
    /** The largest safe integer, 2^53 - 1: a CPTEC city code above it is refused (brasilApi.R19). */
    private const SAFE_MAX = 9007199254740991;

    /**
     * The CNPJ of one company, with its 14 digits (brasilApi.R3, R4).
     *
     * @throws BrasilInterfaceApiException invalid_argument for a CNPJ of the wrong form, invalid_input when the service refuses it, not_found, network, timeout, rate_limited or upstream
     */
    public static function cnpj(
        string $cnpj,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): CnpjInfo {
        $fn = 'brasilApi.cnpj';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $key = self::keyOf($fn, 'cnpj', 'brasilApi.R3', $cnpj, self::DIGITS_14, self::CNPJ_SEPARATORS);

        return self::cnpjOf(new Item($fn, Http::getJson($client, "/api/cnpj/v1/{$key}", new Refusal('cnpj', 'brasilApi.R3'))));
    }

    /**
     * Every bank and payment institution, by ISPB (brasilApi.R5).
     *
     * @return list<Bank>
     * @throws BrasilInterfaceApiException invalid_argument for a bad option, network, timeout, rate_limited or upstream
     */
    public static function banks(?string $baseUrl = null, int|float $timeout = 10, ?string $userAgent = null): array
    {
        $fn = 'brasilApi.banks';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $banks = self::listOf($fn, Http::getJson($client, '/api/banks/v1'), static fn(Item $raw): Bank => self::bankOf($raw));
        \usort($banks, static fn(Bank $a, Bank $b): int => \strcmp($a->ispb, $b->ispb));

        return $banks;
    }

    /**
     * The state and the cities of an area code, or null when there is no such DDD (brasilApi.R6, R7).
     *
     * @throws BrasilInterfaceApiException invalid_argument for a DDD that is not 2 digits, invalid_input when the service refuses it, network, timeout, rate_limited or upstream
     */
    public static function ddd(
        string $ddd,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): ?DddInfo {
        $fn = 'brasilApi.ddd';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $key = self::keyOf($fn, 'ddd', 'brasilApi.R6', $ddd, self::DIGITS_2);

        return Http::recordOr404($client, "/api/ddd/v1/{$key}", static fn(Item $raw): DddInfo => self::dddOf($raw), new Refusal('ddd', 'brasilApi.R6'));
    }

    /**
     * The national holidays of one year, from 1900 to 2199, by date and name (brasilApi.R8, R9).
     *
     * @return list<Holiday>
     * @throws BrasilInterfaceApiException invalid_argument for a year outside 1900 to 2199, network, timeout, not_found, rate_limited or upstream
     */
    public static function holidays(
        mixed $year,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): array {
        $fn = 'brasilApi.holidays';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $checked = self::intIn($fn, 'year', 'brasilApi.R8', $year, self::YEAR_FIRST, self::YEAR_LAST);
        $holidays = self::listOf($fn, Http::getJson($client, "/api/feriados/v1/{$checked}"), static fn(Item $raw): Holiday => self::holidayOf($raw));
        \usort($holidays, static fn(Holiday $a, Holiday $b): int => \strcmp("{$a->date} {$a->name}", "{$b->date} {$b->name}"));

        return $holidays;
    }

    /**
     * The car brands of the FIPE table, by code (brasilApi.R10). The price lookup is not specified (DEC-161).
     *
     * @return list<FipeBrand>
     * @throws BrasilInterfaceApiException invalid_argument for a bad option, network, timeout, rate_limited or upstream
     */
    public static function fipe(?string $baseUrl = null, int|float $timeout = 10, ?string $userAgent = null): array
    {
        $fn = 'brasilApi.fipe';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $brands = self::listOf($fn, Http::getJson($client, '/api/fipe/marcas/v1'), static fn(Item $raw): FipeBrand => self::brandOf($raw));
        \usort($brands, static fn(FipeBrand $a, FipeBrand $b): int => \strcmp($a->code, $b->code));

        return $brands;
    }

    /**
     * One book by its ISBN, with spaces and hyphens removed (brasilApi.R11, R12).
     *
     * @throws BrasilInterfaceApiException invalid_argument for an ISBN of the wrong form, invalid_input when the service refuses it, not_found, network, timeout, rate_limited or upstream
     */
    public static function isbn(
        string $isbn,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): IsbnBook {
        $fn = 'brasilApi.isbn';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $key = \strtoupper(self::keyOf($fn, 'isbn', 'brasilApi.R11', $isbn, self::ISBN, self::ISBN_SEPARATORS));

        return self::isbnOf(new Item($fn, Http::getJson($client, "/api/isbn/v1/{$key}", new Refusal('isbn', 'brasilApi.R11'))));
    }

    /**
     * One NCM code, or null when the code is not in the nomenclature (brasilApi.R13, R14).
     *
     * @throws BrasilInterfaceApiException invalid_argument for a code that is not 8 digits, network, timeout, rate_limited or upstream
     */
    public static function ncm(
        string $code,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): ?NcmCode {
        $fn = 'brasilApi.ncm';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $key = self::keyOf($fn, 'code', 'brasilApi.R13', $code, self::DIGITS_8, self::NCM_SEPARATORS);

        return Http::recordOr404($client, "/api/ncm/v1/{$key}", static fn(Item $raw): NcmCode => self::ncmOf($raw));
    }

    /**
     * The institutions that take part in Pix, by ISPB (brasilApi.R15).
     *
     * @return list<PixParticipant>
     * @throws BrasilInterfaceApiException invalid_argument for a bad option, network, timeout, rate_limited or upstream
     */
    public static function pixParticipants(?string $baseUrl = null, int|float $timeout = 10, ?string $userAgent = null): array
    {
        $fn = 'brasilApi.pixParticipants';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $participants = self::listOf($fn, Http::getJson($client, '/api/pix/v1/participants'), static fn(Item $raw): PixParticipant => self::participantOf($raw));
        \usort($participants, static fn(PixParticipant $a, PixParticipant $b): int => \strcmp($a->ispb, $b->ispb));

        return $participants;
    }

    /**
     * Whether a `.br` domain is free to register (brasilApi.R16, R17). An availability lookup, not RDAP (DEC-66).
     *
     * @throws BrasilInterfaceApiException invalid_argument for a name that is not a `.br` domain, network, timeout, rate_limited or upstream
     */
    public static function registroBrAvailability(
        string $domain,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): DomainAvailability {
        $fn = 'brasilApi.registroBrAvailability';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $key = self::domainOf($fn, $domain);
        $raw = new Item($fn, Http::getJson($client, "/api/registrobr/v1/{$key}"));
        $status = $raw->text('status');
        if (!\in_array($status, ['AVAILABLE', 'REGISTERED', 'UNAVAILABLE'], true)) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }

        return new DomainAvailability($raw->text('fqdn'), $status === 'AVAILABLE');
    }

    /**
     * The reference rates and indexes, by name (brasilApi.R18).
     *
     * @return list<Rate>
     * @throws BrasilInterfaceApiException invalid_argument for a bad option, network, timeout, rate_limited or upstream
     */
    public static function rates(?string $baseUrl = null, int|float $timeout = 10, ?string $userAgent = null): array
    {
        $fn = 'brasilApi.rates';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $rates = self::listOf($fn, Http::getJson($client, '/api/taxas/v1', null, true), static fn(Item $raw): Rate => self::rateOf($raw), $client->numberKey);
        \usort($rates, static fn(Rate $a, Rate $b): int => \strcmp($a->name, $b->name));

        return $rates;
    }

    /**
     * The forecast of a CPTEC city by its city code, or null when there is no such city (brasilApi.R19, R20).
     *
     * @throws BrasilInterfaceApiException invalid_argument for a city code that is not a whole number above 0, network, timeout, rate_limited or upstream
     */
    public static function cptec(
        mixed $cityId,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): ?CptecForecast {
        $fn = 'brasilApi.cptec';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $id = self::intIn($fn, 'cityId', 'brasilApi.R19', $cityId, 1, self::SAFE_MAX);

        return Http::recordOr404($client, "/api/cptec/v1/clima/previsao/{$id}", static fn(Item $raw): CptecForecast => self::forecastOf($raw));
    }

    /**
     * The value trimmed, with the `$strip` characters removed, when it has the `$form`; else invalid_argument (brasilApi.R3, R6, R11, R13).
     */
    private static function keyOf(string $fn, string $field, string $rule, string $value, string $form, ?string $strip = null): string
    {
        if (!Text::withinCap($value)) {
            throw BrasilInterfaceApiException::badArgument($fn, $field, $rule, "{$field} is over 256 code points");
        }
        if (!Text::wellFormed($value)) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: {$field} is not valid text", rule: 'C-NORM-1', field: $field);
        }
        $plain = Text::trimmed($value);
        $key = $strip === null ? $plain : (string) \preg_replace($strip, '', $plain);
        if (\preg_match($form, $key) !== 1) {
            throw BrasilInterfaceApiException::badArgument($fn, $field, $rule, "{$field} has the wrong form");
        }

        return $key;
    }

    /** The domain trimmed and lower-cased in ASCII, when it is a `.br` name of at most 253 characters (brasilApi.R16). */
    private static function domainOf(string $fn, string $value): string
    {
        if (!Text::withinCap($value)) {
            throw BrasilInterfaceApiException::badArgument($fn, 'domain', 'brasilApi.R16', 'domain is over 256 code points');
        }
        if (!Text::wellFormed($value)) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: domain is not valid text", rule: 'C-NORM-1', field: 'domain');
        }
        $key = \strtolower(Text::trimmed($value));
        if (\strlen($key) > self::DOMAIN_LONGEST || \preg_match(self::DOMAIN, $key) !== 1) {
            throw BrasilInterfaceApiException::badArgument($fn, 'domain', 'brasilApi.R16', 'domain is not a .br name');
        }

        return $key;
    }

    /** A whole number from `$low` to `$high`, else invalid_argument (brasilApi.R8, R19). */
    private static function intIn(string $fn, string $field, string $rule, mixed $value, int $low, int $high): int
    {
        if (!\is_int($value) || $value < $low || $value > $high) {
            throw BrasilInterfaceApiException::badArgument($fn, $field, $rule, "{$field} is not a whole number from {$low} to {$high}");
        }

        return $value;
    }

    /**
     * Every item of a list reply, read by `$read` (brasilApi.R5 to R20). A body that is not a list is upstream.
     *
     * @template T
     * @param \Closure(Item): T $read
     * @return list<T>
     */
    private static function listOf(string $fn, mixed $body, \Closure $read, ?string $numberKey = null): array
    {
        return (new Item($fn, $body, $numberKey))->map($read);
    }

    /** brasilApi.R4: a CnpjInfo. */
    private static function cnpjOf(Item $raw): CnpjInfo
    {
        return new CnpjInfo(
            $raw->text('cnpj'),
            $raw->text('razao_social'),
            $raw->text('nome_fantasia'),
            $raw->text('descricao_situacao_cadastral'),
            $raw->optText('data_inicio_atividade'),
            $raw->text('municipio'),
            $raw->text('uf'),
            self::digitsOf($raw, 'cep', 8),
        );
    }

    /** brasilApi.R5: a Bank. */
    private static function bankOf(Item $raw): Bank
    {
        return new Bank($raw->text('ispb'), $raw->text('name'), $raw->optInt('code'), $raw->text('fullName'));
    }

    /** brasilApi.R7: a DddInfo. */
    private static function dddOf(Item $raw): DddInfo
    {
        return new DddInfo($raw->text('state'), $raw->texts('cities'));
    }

    /** brasilApi.R9: a Holiday. */
    private static function holidayOf(Item $raw): Holiday
    {
        return new Holiday($raw->text('date'), $raw->text('name'), $raw->text('type'));
    }

    /** brasilApi.R10: a FipeBrand. */
    private static function brandOf(Item $raw): FipeBrand
    {
        return new FipeBrand($raw->text('valor'), $raw->text('nome'));
    }

    /** A reply text of exactly $count digits once the $drop characters are removed, or upstream (brasilApi.R4, R12, R14). */
    private static function digitsOf(Item $raw, string $name, int $count, string $drop = ''): string
    {
        $value = \str_replace($drop, '', $raw->text($name));
        if (\preg_match('/\A[0-9]{' . $count . '}\z/', $value) !== 1) {
            throw Http::upstream($raw->fn, 'the reply has an unknown shape');
        }

        return $value;
    }

    /** brasilApi.R12: an IsbnBook. */
    private static function isbnOf(Item $raw): IsbnBook
    {
        return new IsbnBook(
            self::digitsOf($raw, 'isbn', 13),
            $raw->text('title'),
            $raw->optText('subtitle'),
            $raw->texts('authors'),
            $raw->optText('publisher'),
            $raw->optInt('year'),
        );
    }

    /** brasilApi.R14: an NcmCode, without the dots of its code. */
    private static function ncmOf(Item $raw): NcmCode
    {
        return new NcmCode(
            self::digitsOf($raw, 'codigo', 8, '.'),
            $raw->text('descricao'),
            $raw->text('data_inicio'),
            $raw->text('data_fim'),
        );
    }

    /** brasilApi.R15: a PixParticipant. */
    private static function participantOf(Item $raw): PixParticipant
    {
        return new PixParticipant(
            $raw->text('ispb'),
            $raw->text('nome'),
            $raw->text('nome_reduzido'),
            $raw->text('modalidade_participacao'),
            $raw->text('tipo_participacao'),
            $raw->optText('inicio_operacao'),
        );
    }

    /** brasilApi.R18: a Rate. */
    private static function rateOf(Item $raw): Rate
    {
        return new Rate($raw->text('nome'), $raw->decimal('valor'));
    }

    /** brasilApi.R20: a CptecForecast. */
    private static function forecastOf(Item $raw): CptecForecast
    {
        return new CptecForecast(
            $raw->text('cidade'),
            $raw->text('estado'),
            $raw->text('atualizado_em'),
            $raw->item('clima')->map(static fn(Item $day): CptecDay => self::dayOf($day)),
        );
    }

    /** brasilApi.R20: a CptecDay. */
    private static function dayOf(Item $raw): CptecDay
    {
        return new CptecDay($raw->text('data'), $raw->text('condicao_desc'), $raw->optInt('min'), $raw->optInt('max'));
    }
}
