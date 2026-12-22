<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Text;

/** IBGE localities and CNAE (ibge.R1 to ibge.R12). A reply that does not have the shape the rules give is upstream. */
final class Ibge
{
    private const BASE_URL = 'https://servicodados.ibge.gov.br';

    /**
     * The 27 states and their regions, by UF.
     *
     * @return list<State>
     * @throws BrasilInterfaceApiException invalid_argument for a bad option, network, timeout, not_found, rate_limited or upstream when the API fails
     */
    public static function listStates(?string $baseUrl = null, int|float $timeout = 10, ?string $userAgent = null): array
    {
        $fn = 'ibge.listStates';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $states = self::listOf($fn, Http::getJson($client, '/api/v1/localidades/estados'), static fn(string $fn, mixed $raw): State => self::stateOf($fn, $raw));
        \usort($states, static fn(State $a, State $b): int => \strcmp($a->uf, $b->uf));

        return $states;
    }

    /**
     * The five regions, by code.
     *
     * @return list<Region>
     * @throws BrasilInterfaceApiException invalid_argument for a bad option, network, timeout, not_found, rate_limited or upstream when the API fails
     */
    public static function listRegions(?string $baseUrl = null, int|float $timeout = 10, ?string $userAgent = null): array
    {
        $fn = 'ibge.listRegions';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $regions = self::listOf($fn, Http::getJson($client, '/api/v1/localidades/regioes'), static fn(string $fn, mixed $raw): Region => self::regionOf($fn, $raw));
        \usort($regions, static fn(Region $a, Region $b): int => \strcmp($a->code, $b->code));

        return $regions;
    }

    /**
     * The municipalities of a UF, by IBGE code.
     *
     * @return list<Municipality>
     * @throws BrasilInterfaceApiException invalid_argument for a bad `uf` or option, network, timeout, not_found, rate_limited or upstream when the API fails
     */
    public static function listMunicipalities(
        string $uf,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): array {
        $fn = 'ibge.listMunicipalities';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $path = '/api/v1/localidades/estados/' . Text::ufOf($fn, $uf) . '/municipios';
        $municipalities = self::listOf($fn, Http::getJson($client, $path), static fn(string $fn, mixed $raw): Municipality => self::municipalityOf($fn, $raw));
        \usort($municipalities, static fn(Municipality $a, Municipality $b): int => \strcmp($a->ibgeCode, $b->ibgeCode));

        return $municipalities;
    }

    /**
     * A municipality by its seven-digit IBGE code, or null when IBGE has none with that code (C-NULL-1).
     *
     * @return ?Municipality
     * @throws BrasilInterfaceApiException invalid_argument for a bad `code` or option, network, timeout, rate_limited or upstream when the API fails
     */
    public static function getMunicipality(
        string $code,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): ?Municipality {
        $fn = 'ibge.getMunicipality';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $path = '/api/v1/localidades/municipios/' . Text::codeOf($fn, $code);

        return self::oneOf($fn, Http::getJson($client, $path), static fn(string $fn, mixed $raw): Municipality => self::municipalityOf($fn, $raw));
    }

    /**
     * A CNAE subclass by its seven-digit code, or null when IBGE has none with that code (C-NULL-1).
     *
     * @return ?CnaeSubclass
     * @throws BrasilInterfaceApiException invalid_argument for a bad `code` or option, network, timeout, rate_limited or upstream when the API fails
     */
    public static function getCnae(
        string $code,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): ?CnaeSubclass {
        $fn = 'ibge.getCnae';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $path = '/api/v2/cnae/subclasses/' . Text::codeOf($fn, $code);

        return self::oneOf($fn, Http::getJson($client, $path), static fn(string $fn, mixed $raw): CnaeSubclass => self::cnaeOf($fn, $raw));
    }

    private static function stateOf(string $fn, mixed $raw): State
    {
        return new State(
            self::id($fn, $raw),
            self::text($fn, $raw, 'sigla'),
            self::text($fn, $raw, 'nome'),
            self::regionOf($fn, self::field($fn, $raw, 'regiao')),
        );
    }

    private static function regionOf(string $fn, mixed $raw): Region
    {
        return new Region(self::id($fn, $raw), self::text($fn, $raw, 'sigla'), self::text($fn, $raw, 'nome'));
    }

    /** The UF is read under `regiao-imediata`: `microrregiao` is null for some municipalities (ibge.R8). */
    private static function municipalityOf(string $fn, mixed $raw): Municipality
    {
        $intermediate = self::field($fn, self::field($fn, $raw, 'regiao-imediata'), 'regiao-intermediaria');

        return new Municipality(
            self::id($fn, $raw),
            self::text($fn, $raw, 'nome'),
            self::text($fn, self::field($fn, $intermediate, 'UF'), 'sigla'),
        );
    }

    private static function cnaeOf(string $fn, mixed $raw): CnaeSubclass
    {
        return new CnaeSubclass(
            self::id($fn, $raw),
            self::text($fn, $raw, 'descricao'),
            self::id($fn, self::field($fn, $raw, 'classe')),
            self::texts($fn, $raw, 'observacoes'),
        );
    }

    /**
     * Every item of a list reply, read by `$read`.
     *
     * @template T
     * @param \Closure(string, mixed): T $read
     * @return list<T>
     */
    private static function listOf(string $fn, mixed $body, \Closure $read): array
    {
        if (!\is_array($body)) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }
        $items = [];
        foreach ($body as $item) {
            $items[] = $read($fn, $item);
        }

        return $items;
    }

    /**
     * The record of a one-object reply, or null for the empty list the API gives for an unknown code (ibge.R11).
     *
     * @template T
     * @param \Closure(string, mixed): T $read
     * @return T|null
     */
    private static function oneOf(string $fn, mixed $body, \Closure $read): mixed
    {
        if (\is_array($body) && $body === []) {
            return null;
        }

        return $read($fn, $body);
    }

    /** One field of an object; a reply that is not an object is upstream (ibge.R12). */
    private static function field(string $fn, mixed $raw, string $name): mixed
    {
        if (!$raw instanceof \stdClass) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }

        return $raw->{$name} ?? null;
    }

    /** The `id` of an object, as text: the API writes it as a number or as text. */
    private static function id(string $fn, mixed $raw): string
    {
        $id = self::field($fn, $raw, 'id');

        return self::textOf($fn, \is_int($id) ? (string) $id : $id);
    }

    private static function text(string $fn, mixed $raw, string $name): string
    {
        return self::textOf($fn, self::field($fn, $raw, $name));
    }

    /** @return list<string> */
    private static function texts(string $fn, mixed $raw, string $name): array
    {
        $values = self::field($fn, $raw, $name);
        if (!\is_array($values)) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }
        $texts = [];
        foreach ($values as $value) {
            $texts[] = self::textOf($fn, $value);
        }

        return $texts;
    }

    private static function textOf(string $fn, mixed $value): string
    {
        if (!\is_string($value)) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }

        return $value;
    }
}
