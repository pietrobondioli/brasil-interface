<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Isodate;
use BrasilInterface\Apis\Internal\Item;
use BrasilInterface\Apis\Internal\Text;

/** Banco Central Focus: the annual market expectations of one indicator (bcbFocus.R1 to R8). */
final class BcbFocus
{
    private const BASE_URL = 'https://olinda.bcb.gov.br';
    private const PATH = '/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais';

    /**
     * Every annual row of one Focus indicator, newest survey first (bcbFocus.R4). One request, no paging.
     *
     * @return list<Expectation>
     * @throws BrasilInterfaceApiException invalid_argument or invalid_input for a bad indicator, network, timeout, not_found, rate_limited or upstream when the API fails
     */
    public static function getExpectations(
        string $indicator,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): array {
        $fn = 'bcbFocus.getExpectations';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $name = self::indicatorOf($fn, $indicator);
        // The OData string literal doubles each quote; the value is then percent-encoded (bcbFocus.R2).
        $filter = 'Indicador%20eq%20%27' . \rawurlencode(\str_replace("'", "''", $name)) . '%27';
        $path = self::PATH . "?\$filter={$filter}&\$orderby=Data%20desc,DataReferencia%20desc&\$format=json";
        $body = Http::getJson($client, $path, null, true);
        $value = $body instanceof \stdClass ? ($body->value ?? null) : null;
        if (!\is_array($value)) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }

        return \array_values(\array_map(static fn(mixed $row): Expectation => self::expectationOf($fn, $row), $value));
    }

    /** The indicator after C-NORM-2: valid text of at most 256 code points, not empty (bcbFocus.R1). */
    private static function indicatorOf(string $fn, string $value): string
    {
        if (!Text::withinCap($value)) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: indicator is over 256 code points", rule: 'bcbFocus.R1', field: 'indicator');
        }
        if (!Text::wellFormed($value)) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: indicator is not valid text", rule: 'bcbFocus.R1', field: 'indicator');
        }
        $text = Text::trimmed($value);
        if ($text === '') {
            throw BrasilInterfaceApiException::badArgument($fn, 'indicator', 'bcbFocus.R1', 'indicator is empty');
        }

        return $text;
    }

    /** One row of the reply as an Expectation (bcbFocus.R3), or upstream. */
    private static function expectationOf(string $fn, mixed $value): Expectation
    {
        if (!$value instanceof \stdClass) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }
        $row = new Item($fn, $value);
        $surveyDate = $row->text('Data');
        if (Isodate::parseDay($surveyDate) === null) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }

        return new Expectation(
            indicator: $row->text('Indicador'),
            detail: self::sentNull($fn, $value, 'IndicadorDetalhe') ? null : $row->text('IndicadorDetalhe'),
            surveyDate: $surveyDate,
            referenceYear: $row->text('DataReferencia'),
            mean: $row->decimal('Media'),
            median: $row->decimal('Mediana'),
            standardDeviation: $row->decimal('DesvioPadrao'),
            min: self::sentNull($fn, $value, 'Minimo') ? null : $row->decimal('Minimo'),
            max: self::sentNull($fn, $value, 'Maximo') ? null : $row->decimal('Maximo'),
            respondents: self::sentNull($fn, $value, 'numeroRespondentes') ? null : self::wholeOf($fn, $value, 'numeroRespondentes'),
            baseCount: self::wholeOf($fn, $value, 'baseCalculo'),
        );
    }

    /**
     * True when the reply sends null for an optional field. A missing key is upstream: null is not a missing key
     * (bcbFocus.R3), and Item reads both as null, so the key is checked here.
     */
    private static function sentNull(string $fn, \stdClass $row, string $name): bool
    {
        if (!\property_exists($row, $name)) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }

        return $row->{$name} === null;
    }

    /**
     * A whole number (bcbFocus.R3), read from the text of its JSON number, so that `16.0` and `1e3` are not whole.
     * The number arrives as {"\u0001": text} (Http::numbersAsText).
     */
    private static function wholeOf(string $fn, \stdClass $row, string $name): int
    {
        $number = $row->{$name} ?? null;
        $text = $number instanceof \stdClass && \count(\get_object_vars($number)) === 1 ? ($number->{"\u{1}"} ?? null) : null;
        $whole = \is_string($text) ? \filter_var($text, FILTER_VALIDATE_INT) : false;
        if ($whole === false) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }

        return $whole;
    }
}
