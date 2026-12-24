<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

use BrasilInterface\Apis\Internal\Http;
use BrasilInterface\Apis\Internal\Isodate;
use BrasilInterface\Apis\Internal\Item;
use BrasilInterface\Apis\Internal\Text;

/** Banco Central PTAX: the closing rate of a currency on a day (bcbPtax.R1 to R8). */
final class BcbPtax
{
    private const BASE_URL = 'https://olinda.bcb.gov.br';
    private const CLOSING = 'Fechamento PTAX'; // R4: the closing bulletin
    private const CURRENCY = '/\A[A-Za-z]{3}\z/';

    /**
     * The closing PTAX rate of `currency` on `date`, or null when there is none (bcbPtax.R5). `date` is ISO text (C-SIG-10).
     *
     * @throws BrasilInterfaceApiException invalid_argument or invalid_input for a bad argument, network, timeout, not_found, rate_limited or upstream when the API fails
     */
    public static function getRate(
        string $currency,
        string $date,
        ?string $baseUrl = null,
        int|float $timeout = 10,
        ?string $userAgent = null,
    ): ?PtaxRate {
        $fn = 'bcbPtax.getRate';
        $client = Http::client($fn, self::BASE_URL, $baseUrl, $timeout, $userAgent);
        $code = self::currencyOf($fn, $currency);
        if (Isodate::parseDay($date) === null) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: not an ISO date", rule: 'bcbPtax.R2', field: 'date');
        }
        [$year, $month, $day] = \explode('-', $date);
        // The service reads the date month first (bcbPtax.R3); the characters here need no encoding.
        $path = '/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)'
            . "?@moeda='{$code}'&@dataCotacao='{$month}-{$day}-{$year}'"
            . '&$format=json';
        $closing = self::closingOf($fn, Http::getJson($client, $path, null, true, 'bcbPtax.R6'), $client->numberKey);
        if ($closing === null) {
            return null;
        }

        return new PtaxRate($date, $code, $closing->decimal('cotacaoCompra'), $closing->decimal('cotacaoVenda'));
    }

    /**
     * The currency after C-NORM-2 and C-NORM-5: three ASCII letters, or invalid_argument (bcbPtax.R1).
     */
    private static function currencyOf(string $fn, string $value): string
    {
        if (!Text::withinCap($value)) {
            throw BrasilInterfaceApiException::badArgument($fn, 'currency', 'bcbPtax.R1', 'currency is over 256 code points');
        }
        if (!Text::wellFormed($value)) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: currency is not valid text", rule: 'bcbPtax.R1', field: 'currency');
        }
        $code = Text::trimmed($value);
        if (\preg_match(self::CURRENCY, $code) !== 1) {
            throw BrasilInterfaceApiException::badArgument($fn, 'currency', 'bcbPtax.R1', 'currency must be three ASCII letters');
        }

        return \strtoupper($code);
    }

    /**
     * The closing bulletin with the latest `dataHoraCotacao` (bcbPtax.R4), or null when there is none (R5). Every row
     * must have its text fields; a missing one is upstream.
     */
    private static function closingOf(string $fn, mixed $body, string $numberKey): ?Item
    {
        $closing = null;
        $latest = '';
        $rows = (new Item($fn, $body, $numberKey))->item('value')->map(static fn(Item $row): Item => $row);
        foreach ($rows as $row) {
            $bulletin = $row->text('tipoBoletim');
            $when = $row->text('dataHoraCotacao');
            if ($bulletin === self::CLOSING && ($closing === null || \strcmp($when, $latest) > 0)) {
                $closing = $row;
                $latest = $when;
            }
        }

        return $closing;
    }
}
