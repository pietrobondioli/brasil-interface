<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * CNS, the Brazilian health card number: 15 digits, definitive (first digit 1 or 2) or provisional (7, 8 or 9)
 * (cns.R1 to cns.R7). `format()` and `parse()` give the digits with no mask (DEC-105).
 */
final class Cns
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A[0-9]{15}\z/';
    /** The weights of the 15 digits, from 15 down to 1 (R4, R7). */
    private const WEIGHTS = [15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1];

    /** Whether the value has the right shape and check digits (cns.R1 to cns.R7). Never throws for the value. */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::checksOk($s);
    }

    /**
     * The 15 canonical digits, with no mask (DEC-105). Checks the shape only.
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape
     */
    public static function format(string $value): string
    {
        return self::canonical('cns.format', $value);
    }

    /**
     * The 15-digit canonical form. Checks the shape only.
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape
     */
    public static function parse(string $value): string
    {
        return self::canonical('cns.parse', $value);
    }

    /** The canonical CNS, or invalid_input naming the rule of the first check the value fails. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::failedRule($value),
            );
    }

    /** cns.R2 for any character that is not a digit, else cns.R1 (the length). */
    private static function failedRule(string $value): string
    {
        $bare = \str_replace(self::SEPARATORS, '', Normalise::bounded($value) ?? '');

        return \preg_match('/[^0-9]/', $bare) === 1 ? 'cns.R2' : 'cns.R1';
    }

    /** The first digit names the type (DEC-104): 1 or 2 is definitive, 7, 8 or 9 provisional. */
    private static function checksOk(string $s): bool
    {
        $first = $s[0];
        if ($first === '1' || $first === '2') {
            return self::definitiveOk($s);
        }
        if ($first === '7' || $first === '8' || $first === '9') {
            return self::weighted($s, 15) % 11 === 0;
        }

        return false;
    }

    /** A definitive number: the check digit, or the R5 case where the remainder is 1 (R4 to R6). */
    private static function definitiveOk(string $s): bool
    {
        $total = self::weighted($s, 11);
        $r = $total % 11;
        if ($r === 1) {
            return \substr($s, 11, 3) === '001' && (int) $s[14] === 11 - ($total + 2) % 11;
        }
        $dv = $r === 0 ? 0 : 11 - $r;

        return \substr($s, 11, 3) === '000' && (int) $s[14] === $dv;
    }

    /** The weighted sum of the first $n digits, weights 15 down to 1 (R4, R7). */
    private static function weighted(string $s, int $n): int
    {
        return Digits::weightedSum($s, \array_slice(self::WEIGHTS, 0, $n));
    }
}
