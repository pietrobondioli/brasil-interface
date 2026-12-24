<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Item;
use BrasilInterface\Apis\Internal\Text;

/** CEP lookups on ViaCEP and BrasilAPI (cep.R9 to cep.R28). Neither provider is a rule source (DEC-53). */
final class Cep
{
    private const VIA_CEP = 'https://viacep.com.br';
    private const BRASIL_API = 'https://brasilapi.com.br';
    private const SEPARATORS = '/[.\- ]/';
    private const EIGHT_DIGITS = '/\A[0-9]{8}\z/';
    /** The shortest city or street a search takes (cep.R13). */
    private const MIN_SEARCH = 3;

    /**
     * The address of one CEP, or null when the provider does not have it (cep.R11, R26, R27). The default provider is ViaCEP.
     *
     * @throws BrasilInterfaceApiException invalid_input for a CEP that is not 8 digits, invalid_argument for a bad option, network, timeout, not_found, rate_limited or upstream when the provider fails
     */
    public static function getAddressInfo(
        string $cep,
        Provider $provider = Provider::ViaCep,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): ?CepAddress {
        $fn = 'cep.getAddressInfo';
        $isBrasilApi = $provider === Provider::BrasilApi;
        $client = Http::client($fn, $isBrasilApi ? self::BRASIL_API : self::VIA_CEP, $baseUrl, $timeout, $userAgent);
        $key = self::cepOf($fn, $cep);
        if ($isBrasilApi) {
            return Http::recordOr404($client, "/api/cep/v2/{$key}", static fn(Item $raw): CepAddress => self::brasilApiOf($raw));
        }
        $body = Http::getJson($client, "/ws/{$key}/json/");

        return self::isNotFound($body) ? null : self::viaCepOf(new Item($fn, $body));
    }

    /**
     * The addresses of a UF, city and street search on ViaCEP, in the order of the reply, at most 50 (cep.R14, R28).
     *
     * @return list<CepAddress>
     * @throws BrasilInterfaceApiException invalid_argument for a bad `uf` or option, invalid_input for a city or street under 3 characters, network, timeout, rate_limited or upstream when ViaCEP fails
     */
    public static function getInfoByAddress(
        string $uf,
        string $city,
        string $street,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): array {
        $fn = 'cep.getInfoByAddress';
        $client = Http::client($fn, self::VIA_CEP, $baseUrl, $timeout, $userAgent);
        $state = Text::ufOf($fn, $uf);
        $town = self::termOf($fn, 'city', $city);
        $road = self::termOf($fn, 'street', $street);
        $body = Http::getJson($client, '/ws/' . $state . '/' . \rawurlencode($town) . '/' . \rawurlencode($road) . '/json/');

        return (new Item($fn, $body))->map(static fn(Item $raw): CepAddress => self::viaCepOf($raw));
    }

    /** The rule of the first step a wrong CEP breaks (as core `brokenRule`): a symbol cep.R2, an ASCII letter cep.R3, else the length cep.R1. */
    private static function brokenRule(string $value): string
    {
        $bare = (string) \preg_replace(self::SEPARATORS, '', Text::trimmed($value));
        if (\preg_match('/[^0-9A-Za-z]/', $bare) === 1) {
            return 'cep.R2';
        }

        return \preg_match('/[A-Za-z]/', $bare) === 1 ? 'cep.R3' : 'cep.R1';
    }

    /** The CEP once trimmed and without its separators, or invalid_input naming the rule of the first step it breaks (cep.R1 to cep.R3). */
    private static function cepOf(string $fn, string $value): string
    {
        if (!Text::withinCap($value)) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: cep is over 256 code points", rule: 'cep.R1', field: 'cep');
        }
        if (!Text::wellFormed($value)) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: cep is not valid text", rule: 'C-NORM-1', field: 'cep');
        }
        $key = (string) \preg_replace(self::SEPARATORS, '', Text::trimmed($value));
        if (\preg_match(self::EIGHT_DIGITS, $key) !== 1) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: cep is not 8 digits", rule: self::brokenRule($value), field: 'cep');
        }

        return $key;
    }

    /** A search term once trimmed, or invalid_input when it is not valid text or has fewer than three characters (cep.R13, C-NORM-1). */
    private static function termOf(string $fn, string $field, string $value): string
    {
        if (!Text::withinCap($value)) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: {$field} is over 256 code points", rule: 'cep.R13', field: $field);
        }
        if (!Text::wellFormed($value)) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: {$field} is not valid text", rule: 'C-NORM-1', field: $field);
        }
        $term = Text::trimmed($value);
        if ((int) \preg_match_all('/./su', $term) < self::MIN_SEARCH) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: {$field} has fewer than 3 characters", rule: 'cep.R13', field: $field);
        }

        return $term;
    }

    /** cep.R26: ViaCEP answers 200 with `erro` set when it does not have the CEP, as text or as a boolean. */
    private static function isNotFound(mixed $body): bool
    {
        return $body instanceof \stdClass && isset($body->erro) && ($body->erro === 'true' || $body->erro === true);
    }

    /** cep.R25: the ViaCEP fields, with `cep` without its hyphen. */
    private static function viaCepOf(Item $raw): CepAddress
    {
        return new CepAddress(
            self::digitsOf($raw->fn, \str_replace('-', '', $raw->text('cep'))),
            $raw->text('uf'),
            $raw->text('localidade'),
            $raw->text('bairro'),
            $raw->text('logradouro'),
        );
    }

    /** cep.R25: the BrasilAPI fields. */
    private static function brasilApiOf(Item $raw): CepAddress
    {
        return new CepAddress(
            self::digitsOf($raw->fn, $raw->text('cep')),
            $raw->text('state'),
            $raw->text('city'),
            $raw->text('neighborhood'),
            $raw->text('street'),
        );
    }

    /** Eight digits from a provider reply, or upstream (cep.R25). */
    private static function digitsOf(string $fn, string $value): string
    {
        if (\preg_match(self::EIGHT_DIGITS, $value) !== 1) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }

        return $value;
    }
}
