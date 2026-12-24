<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Steps;

/**
 * CNPJ, the company number, including the alphanumeric form (cnpj.R1 to cnpj.R13).
 * `generate()` returns test data only.
 *
 * Text arguments are `string`: under `strict_types`, a value that is not a string raises `\TypeError` before the function runs (C-NORM-1).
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

        return $s !== null && self::wrongDigitRule($s) === null;
    }

    /**
     * Root (positions 1-8), branch (9-12) and check digits (13-14) of a valid CNPJ (cnpj.R12).
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape (cnpj.R1)
     * @throws BrasilInterfaceException invalid_check_digit when the first (cnpj.R5) or second (cnpj.R6) check digit is wrong
     */
    public static function getInfo(string $value): CnpjInfo
    {
        $s = Normalise::canonicalOrThrow('cnpj.getInfo', $value, self::SEPARATORS, self::PATTERN, 'cnpj.R1', upper: true, steps: new Steps('cnpj.R2', 'cnpj.R1', 'cnpj.R1', chars: 'A-Z0-9'));
        $wrong = self::wrongDigitRule($s);
        if ($wrong !== null) {
            throw new BrasilInterfaceException(ErrorKind::InvalidCheckDigit, 'cnpj.getInfo', 'cnpj.getInfo: check digits do not match', rule: $wrong);
        }

        return new CnpjInfo(\substr($s, 0, 8), \substr($s, 8, 4), \substr($s, 12, 2));
    }

    /**
     * The CNPJ with its mask, `00.000.000/0000-00`.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, Normalise::canonicalOrThrow('cnpj.format', $value, self::SEPARATORS, self::PATTERN, 'cnpj.R1', upper: true, steps: new Steps('cnpj.R2', 'cnpj.R1', 'cnpj.R1', chars: 'A-Z0-9')));
    }

    /**
     * The fourteen characters of a CNPJ, without separators.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function parse(string $value): string
    {
        return Normalise::canonicalOrThrow('cnpj.parse', $value, self::SEPARATORS, self::PATTERN, 'cnpj.R1', upper: true, steps: new Steps('cnpj.R2', 'cnpj.R1', 'cnpj.R1', chars: 'A-Z0-9'));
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

    /** The rule of the first check digit that is wrong (R5, then R6), or null when both match. CNPJ has no all-same rule. */
    private static function wrongDigitRule(string $s): ?string
    {
        if (Digits::mod11(Digits::weightedSum($s, self::W1)) !== Digits::value($s, 12)) {
            return 'cnpj.R5';
        }
        if (Digits::mod11(Digits::weightedSum($s, self::W2)) !== Digits::value($s, 13)) {
            return 'cnpj.R6';
        }

        return null;
    }

    private static function build(): string
    {
        $base = Digits::random(12, Digits::ALNUM_UPPER);
        $dv1 = Digits::mod11(Digits::weightedSum($base, self::W1));
        $dv2 = Digits::mod11(Digits::weightedSum($base . $dv1, self::W2));

        return $base . $dv1 . $dv2;
    }
}
