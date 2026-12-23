<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

use BrasilInterface\Apis\Internal\Client;
use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Isodate;

/** Banco Central time series (SGS): the points of a series between two dates (bcbSgs.R1 to bcbSgs.R13). */
final class BcbSgs
{
    private const BASE_URL = 'https://api.bcb.gov.br';
    private const REPLY_DATE = '/\A(?<day>[0-9]{2})\/(?<month>[0-9]{2})\/(?<year>[0-9]{4})\z/';
    private const DECIMAL = '/\A-?[0-9]+(?:\.[0-9]+)?\z/';
    private const MAX_CODE = 9007199254740991; // R1: 2^53 - 1
    private const SELIC = 11; // R11: the daily Selic rate
    private const IPCA = 433; // R12: the monthly IPCA change
    private const CDI = 12; // R13: the daily CDI rate

    /**
     * The points of a series from `startDate` to `endDate`, both included, in date order. Dates are ISO text (C-SIG-10).
     *
     * @return list<SeriesPoint>
     * @throws BrasilInterfaceApiException invalid_argument or invalid_input for a bad argument, network, timeout, not_found, rate_limited or upstream when the API fails
     */
    public static function getSeries(
        mixed $code,
        string $startDate,
        string $endDate,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): array {
        $fn = 'bcbSgs.getSeries';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        if (!\is_int($code) || $code < 1 || $code > self::MAX_CODE) {
            throw BrasilInterfaceApiException::badArgument($fn, 'code', 'bcbSgs.R1', 'code must be 1 to 2^53 - 1');
        }

        return self::pointsBetween($client, $code, $startDate, $endDate);
    }

    /**
     * The daily Selic rate (series 11), from `startDate` to `endDate`, both included, in date order (bcbSgs.R11).
     *
     * @return list<SeriesPoint>
     * @throws BrasilInterfaceApiException invalid_argument or invalid_input for a bad argument, network, timeout, not_found, rate_limited or upstream when the API fails
     */
    public static function selic(
        string $startDate,
        string $endDate,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): array {
        $client = Http::client('bcbSgs.selic', self::BASE_URL, $baseUrl, $timeout, $userAgent);

        return self::pointsBetween($client, self::SELIC, $startDate, $endDate);
    }

    /**
     * The monthly IPCA change (series 433), from `startDate` to `endDate`, both included, in date order (bcbSgs.R12).
     *
     * @return list<SeriesPoint>
     * @throws BrasilInterfaceApiException invalid_argument or invalid_input for a bad argument, network, timeout, not_found, rate_limited or upstream when the API fails
     */
    public static function ipca(
        string $startDate,
        string $endDate,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): array {
        $client = Http::client('bcbSgs.ipca', self::BASE_URL, $baseUrl, $timeout, $userAgent);

        return self::pointsBetween($client, self::IPCA, $startDate, $endDate);
    }

    /**
     * The daily CDI rate (series 12), from `startDate` to `endDate`, both included, in date order (bcbSgs.R13).
     *
     * @return list<SeriesPoint>
     * @throws BrasilInterfaceApiException invalid_argument or invalid_input for a bad argument, network, timeout, not_found, rate_limited or upstream when the API fails
     */
    public static function cdi(
        string $startDate,
        string $endDate,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): array {
        $client = Http::client('bcbSgs.cdi', self::BASE_URL, $baseUrl, $timeout, $userAgent);

        return self::pointsBetween($client, self::CDI, $startDate, $endDate);
    }

    /**
     * The points of series `$code` between two dates, in date order (bcbSgs.R2 to R7).
     *
     * @return list<SeriesPoint>
     */
    private static function pointsBetween(Client $client, int $code, string $startDate, string $endDate): array
    {
        $start = self::dayOf($client->fn, $startDate);
        $end = self::dayOf($client->fn, $endDate);
        if ($start > $end) {
            throw BrasilInterfaceApiException::badArgument($client->fn, 'startDate', 'bcbSgs.R2', 'startDate is after endDate');
        }
        $points = [];
        foreach (self::windows($start, $end) as [$from, $to]) {
            $range = 'dataInicial=' . self::brazilian($from) . '&dataFinal=' . self::brazilian($to);
            $path = "/dados/serie/bcdata.sgs.{$code}/dados?formato=json&{$range}";
            \array_push($points, ...self::windowPoints($client, $path));
        }
        \usort($points, static fn(SeriesPoint $a, SeriesPoint $b): int => \strcmp($a->date, $b->date));

        return $points;
    }

    /** The day of a date argument, or invalid_input for a date that does not exist (C-SIG-10). */
    private static function dayOf(string $fn, mixed $value): int
    {
        return Isodate::parseDay($value)
            ?? throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: not an ISO date", rule: 'bcbSgs.R2');
    }

    /**
     * Consecutive windows of at most ten years, in date order (bcbSgs.R3).
     *
     * @return list<array{int, int}>
     */
    private static function windows(int $start, int $end): array
    {
        $last = Isodate::tenYearsLater($start) - 1;
        if ($last >= $end) {
            return [[$start, $end]];
        }

        return [[$start, $last], ...self::windows($last + 1, $end)];
    }

    /** The `dd/MM/yyyy` form the API reads (bcbSgs.R4). */
    private static function brazilian(int $day): string
    {
        return \implode('/', \array_reverse(\explode('-', Isodate::isoDate($day))));
    }

    /**
     * The points of one window. A 404 with an `erro` object means there are none (bcbSgs.R6, R7).
     *
     * @return list<SeriesPoint>
     */
    private static function windowPoints(Client $client, string $path): array
    {
        $reply = Http::get($client, $path);
        $body = \json_decode($reply->body);
        if ($reply->status === 404) {
            $erro = $body instanceof \stdClass ? ($body->erro ?? null) : null;
            if (\is_array($erro) || $erro instanceof \stdClass) {
                return [];
            }

            throw new BrasilInterfaceApiException(ApiErrorKind::NotFound, $client->fn, "{$client->fn}: HTTP 404", rule: 'bcbSgs.R7');
        }
        if (!\is_array($body)) {
            throw Http::upstream($client->fn, 'the reply has an unknown shape');
        }
        $points = [];
        foreach ($body as $item) {
            $points[] = self::pointOf($client->fn, $item);
        }

        return $points;
    }

    /** One object of a reply: `data` as dd/MM/yyyy and `valor` as a decimal text (bcbSgs.R5). */
    private static function pointOf(string $fn, mixed $item): SeriesPoint
    {
        $data = $item instanceof \stdClass ? ($item->data ?? null) : null;
        $valor = $item instanceof \stdClass ? ($item->valor ?? null) : null;
        $parts = [];
        if (!\is_string($data) || \preg_match(self::REPLY_DATE, $data, $parts) !== 1) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }
        $date = "{$parts['year']}-{$parts['month']}-{$parts['day']}";
        if (Isodate::parseDay($date) === null || !\is_string($valor) || \preg_match(self::DECIMAL, $valor) !== 1) {
            throw Http::upstream($fn, 'the reply has an unknown shape');
        }

        return new SeriesPoint($date, $valor);
    }
}
