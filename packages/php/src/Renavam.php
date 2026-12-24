<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * RENAVAM, the vehicle registry number (renavam.R1 to renavam.R8). `generate()` returns test data only.
 *
 * Text arguments are `string`: under `strict_types`, a value that is not a string raises `\TypeError` before the function runs (C-NORM-1).
 */
final class Renavam
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A[0-9]{9}(?:[0-9]{2})?\z/';
    private const W = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

    /**
     * Whether the value is a RENAVAM with its check digit right.
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);
        if ($s === null) {
            return false;
        }
        // A 9-digit historical code gets `00` on the left (renavam.R3).
        $s = \strlen($s) === 9 ? '00' . $s : $s;

        return self::checkDigit($s) === Digits::value($s, 10);
    }

    /**
     * A random valid RENAVAM. Test data only.
     */
    public static function generate(): string
    {
        $base = Digits::random(10, Digits::DIGITS);

        return $base . self::checkDigit($base);
    }

    /** Check digit of the first 10 digits (renavam.R6): (sum * 10) mod 11, with 10 giving 0. */
    private static function checkDigit(string $s): int
    {
        $r = (Digits::weightedSum($s, self::W) * 10) % 11;

        return $r === 10 ? 0 : $r;
    }
}
