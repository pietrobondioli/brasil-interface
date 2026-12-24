<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Steps;

/**
 * PIS/PASEP, the worker number (pis.R1 to pis.R9). `generate()` returns test data only.
 *
 * Text arguments are `string`: under `strict_types`, a value that is not a string raises `\TypeError` before the function runs (C-NORM-1).
 */
final class Pis
{
    private const SEPARATORS = ' .-';
    private const PATTERN = '/\A[0-9]{11}\z/';
    private const MASK = 'ddd.ddddd.dd-d';
    private const W = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

    /**
     * Whether the value is a PIS with its check digit right.
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::valid($s);
    }

    /**
     * The PIS with its mask, `000.00000.00-0`.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, Normalise::canonicalOrThrow('pis.format', $value, self::SEPARATORS, self::PATTERN, 'pis.R1', steps: new Steps('pis.R2', 'pis.R1', 'pis.R1')));
    }

    /**
     * The eleven digits of a PIS, without separators.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function parse(string $value): string
    {
        return Normalise::canonicalOrThrow('pis.parse', $value, self::SEPARATORS, self::PATTERN, 'pis.R1', steps: new Steps('pis.R2', 'pis.R1', 'pis.R1'));
    }

    /**
     * A random valid PIS. Test data only.
     *
     * @param bool $formatted return the masked form
     */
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
