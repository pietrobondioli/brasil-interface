<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * PIS/PASEP, the worker number (pis.R1 to pis.R9). `generate()` returns test data only.
 *
 * Text arguments are `mixed` on purpose: a value that is not a string is not valid, never a `\TypeError` (C-NORM-1).
 */
final class Pis
{
    private const SEPARATORS = ' .-';
    private const PATTERN = '/\A[0-9]{11}\z/';
    private const MASK = 'ddd.ddddd.dd-d';
    private const W = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

    public static function isValid(mixed $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::valid($s);
    }

    public static function format(mixed $value): string
    {
        return Digits::mask(self::MASK, Normalise::canonicalOrThrow('pis.format', $value, self::SEPARATORS, self::PATTERN));
    }

    public static function parse(mixed $value): string
    {
        return Normalise::canonicalOrThrow('pis.parse', $value, self::SEPARATORS, self::PATTERN);
    }

    public static function generate(bool $formatted = false): string
    {
        do {
            $base = Digits::random(10, Digits::DIGITS);
            $s = $base . Digits::mod11(Digits::weightedSum($base, self::W));
        } while (!self::valid($s));

        return $formatted ? Digits::mask(self::MASK, $s) : $s;
    }

    /** The check digit matches (R3 to R5), and the value is not 00000000000 (R6). */
    private static function valid(string $s): bool
    {
        return $s !== '00000000000' && Digits::mod11(Digits::weightedSum($s, self::W)) === Digits::value($s, 10);
    }
}
