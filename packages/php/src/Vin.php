<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Normalise;

/**
 * The 17-character vehicle identification number, chassi (vin.R1 to vin.R9). `permissive` checks the shape and the model
 * year code in position 10; `strict` also checks the check digit in position 9 (C-MODE-1, DEC-65).
 */
final class Vin
{
    private const SEPARATORS = ' ';
    // 17 characters of the 33 allowed (vin.R2), with a model year code in position 10 (vin.R4).
    private const PATTERN = '/\A[0-9A-HJ-NPR-Z]{9}[A-HJ-NPR-TV-Y1-9][0-9A-HJ-NPR-Z]{7}\z/';
    /** Weights of positions 1 to 17; position 9 has weight 0 (vin.R7). */
    private const WEIGHTS = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2];
    /** The value of each character (vin.R8). Digits are their own value. */
    private const VALUES = [
        '0' => 0, '1' => 1, '2' => 2, '3' => 3, '4' => 4, '5' => 5, '6' => 6, '7' => 7, '8' => 8, '9' => 9,
        'A' => 1, 'B' => 2, 'C' => 3, 'D' => 4, 'E' => 5, 'F' => 6, 'G' => 7, 'H' => 8,
        'J' => 1, 'K' => 2, 'L' => 3, 'M' => 4, 'N' => 5, 'P' => 7, 'R' => 9,
        'S' => 2, 'T' => 3, 'U' => 4, 'V' => 5, 'W' => 6, 'X' => 7, 'Y' => 8, 'Z' => 9,
    ];

    /**
     * Whether the value is a VIN of the right shape with a valid model year code (vin.R1 to R4). In `strict` mode the
     * 9th position must also be the check digit (vin.R5 to R7).
     */
    public static function isValid(string $value, Mode $mode = Mode::Permissive): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN, upper: true);

        return $s !== null && ($mode === Mode::Permissive || self::checkDigitOk($s));
    }

    /** The 9th position is the weighted sum mod 11, with 10 written as `X` (vin.R7). */
    private static function checkDigitOk(string $s): bool
    {
        $sum = 0;
        foreach (self::WEIGHTS as $i => $weight) {
            $sum += self::VALUES[$s[$i]] * $weight;
        }
        $remainder = $sum % 11;

        return $s[8] === ($remainder === 10 ? 'X' : (string) $remainder);
    }
}
