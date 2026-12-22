<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * The Brazilian IBAN: BR, 25 digits, the account type and the holder, 29 characters (iban.R1 to iban.R7).
 */
final class Iban
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\ABR[0-9]{25}[0-9A-Z]{2}\z/';
    private const MASK = 'dddd dddd dddd dddd dddd dddd dddd d';
    private const PAIR_MIN = 2; // R3: the check pair is 02 to 98
    private const PAIR_MAX = 98;

    /** Whether the value is a Brazilian IBAN with the right check pair and mod-97 check (iban.R1, R3, R4). */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN, true);

        return $s !== null && self::checkOk($s);
    }

    /**
     * The canonical form in groups of four, separated by a space.
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::canonical('iban.format', $value));
    }

    /**
     * The 29-character canonical form. No check digits.
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape
     */
    public static function parse(string $value): string
    {
        return self::canonical('iban.parse', $value);
    }

    /**
     * The ISPB, branch, account, account type and holder of a valid IBAN.
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape, invalid_check_digit for a wrong check pair:
     *                                  iban.R3 when out of range, iban.R4 otherwise
     */
    public static function getInfo(string $value): IbanInfo
    {
        $s = self::canonical('iban.getInfo', $value);
        if (!self::checkOk($s)) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidCheckDigit,
                'iban.getInfo',
                'iban.getInfo: wrong check digits',
                rule: self::pairInRange($s) ? 'iban.R4' : 'iban.R3',
            );
        }

        return new IbanInfo(\substr($s, 4, 8), \substr($s, 12, 5), \substr($s, 17, 10), \substr($s, 27, 1), \substr($s, 28));
    }

    /** The canonical IBAN, or invalid_input naming iban.R1. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonicalOrThrow($fn, $value, self::SEPARATORS, self::PATTERN, 'iban.R1', true);
    }

    private static function pairInRange(string $s): bool
    {
        $pair = (int) \substr($s, 2, 2);

        return $pair >= self::PAIR_MIN && $pair <= self::PAIR_MAX;
    }

    private static function checkOk(string $s): bool
    {
        return self::pairInRange($s) && self::mod97($s) === 1;
    }

    /** The number mod 97 of the IBAN moved to the end, each letter as A=10 to Z=35 (R4). Digit by digit, so no overflow. */
    private static function mod97(string $s): int
    {
        $rotated = \substr($s, 4) . 'BR' . \substr($s, 2, 2);
        $r = 0;
        foreach (\str_split($rotated) as $c) {
            $digits = \ctype_alpha($c) ? (string) (\ord($c) - 55) : $c;
            foreach (\str_split($digits) as $d) {
                $r = ($r * 10 + (int) $d) % 97;
            }
        }

        return $r;
    }
}
