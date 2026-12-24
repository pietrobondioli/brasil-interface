<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Steps;

/**
 * CNH, the driver licence number (cnh.R1 to cnh.R11). `generate()` returns test data only.
 *
 * Text arguments are `string`: under `strict_types`, a value that is not a string raises `\TypeError` before the function runs (C-NORM-1).
 */
final class Cnh
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A[0-9]{11}\z/';
    private const W_DV1 = [9, 8, 7, 6, 5, 4, 3, 2, 1];
    private const W_DV2 = [1, 2, 3, 4, 5, 6, 7, 8, 9];

    /**
     * Whether the value is a CNH with both check digits right.
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::valid($s);
    }

    /**
     * The eleven digits of a CNH, without separators.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function parse(string $value): string
    {
        return Normalise::canonicalOrThrow('cnh.parse', $value, self::SEPARATORS, self::PATTERN, 'cnh.R1', steps: new Steps('cnh.R3', 'cnh.R2', 'cnh.R1'));
    }

    /**
     * A random valid CNH. Test data only.
     */
    public static function generate(): string
    {
        do {
            $base = Digits::random(9, Digits::DIGITS);
            [$dv1, $dv2] = self::checkDigits($base);
            $s = $base . $dv1 . $dv2;
        } while (!self::valid($s));

        return $s;
    }

    /** Not all one digit (cnh.R6), and both check digits match (cnh.R4, R5). */
    private static function valid(string $s): bool
    {
        if (Digits::allSame($s)) {
            return false;
        }
        return self::checkDigits(\substr($s, 0, 9)) === [Digits::value($s, 9), Digits::value($s, 10)];
    }

    /**
     * DV1, then DV2 from it (cnh.R4, R5). When DV1 is 10 (remainder 10), DV2 takes the `dsc` step of 2.
     *
     * @return array{int, int}
     */
    private static function checkDigits(string $base): array
    {
        $r1 = Digits::weightedSum($base, self::W_DV1) % 11;
        $dv1 = $r1 === 10 ? 0 : $r1;
        $dsc = $r1 === 10 ? 2 : 0;
        $x2 = (Digits::weightedSum($base, self::W_DV2) % 11 - $dsc + 11) % 11;

        return [$dv1, $x2 === 10 ? 0 : $x2];
    }
}
