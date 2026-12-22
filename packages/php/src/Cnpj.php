<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * CNPJ, the company number, including the alphanumeric form (cnpj.R1 to cnpj.R13).
 * `generate()` returns test data only.
 *
 * Text arguments are `mixed` on purpose: a value that is not a string is not valid, never a `\TypeError` (C-NORM-1).
 */
final class Cnpj
{
    private const SEPARATORS = ' ./-';
    private const PATTERN = '/\A[0-9A-Z]{12}[0-9]{2}\z/';
    private const MASK = 'dd.ddd.ddd/dddd-dd';
    private const W1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    private const W2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

    /**
     * Whether the value is a CNPJ with both check digits right.
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN, upper: true);

        return $s !== null && self::checkDigitsOk($s);
    }

    /**
     * The CNPJ with its mask, `00.000.000/0000-00`.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, Normalise::canonicalOrThrow('cnpj.format', $value, self::SEPARATORS, self::PATTERN, 'cnpj.R1', upper: true));
    }

    /**
     * The fourteen characters of a CNPJ, without separators.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function parse(string $value): string
    {
        return Normalise::canonicalOrThrow('cnpj.parse', $value, self::SEPARATORS, self::PATTERN, 'cnpj.R1', upper: true);
    }

    /**
     * A random valid CNPJ. Test data only.
     *
     * @param bool $formatted return the masked form
     */
    public static function generate(bool $formatted = false): string
    {
        $s = self::build();

        return $formatted ? Digits::mask(self::MASK, $s) : $s;
    }

    /** Both check digits match (R5, R6). CNPJ has no all-same rule. */
    private static function checkDigitsOk(string $s): bool
    {
        $dv1 = Digits::mod11(Digits::weightedSum($s, self::W1));
        $dv2 = Digits::mod11(Digits::weightedSum($s, self::W2));

        return $dv1 === Digits::value($s, 12) && $dv2 === Digits::value($s, 13);
    }

    private static function build(): string
    {
        $base = Digits::random(12, Digits::ALNUM_UPPER);
        $dv1 = Digits::mod11(Digits::weightedSum($base, self::W1));
        $dv2 = Digits::mod11(Digits::weightedSum($base . $dv1, self::W2));

        return $base . $dv1 . $dv2;
    }
}
