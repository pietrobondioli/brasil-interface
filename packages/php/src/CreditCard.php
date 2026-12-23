<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Normalise;

/**
 * The payment card number (PAN): 12 to 19 digits, the last one a Luhn check digit (creditCard.R1 to creditCard.R7).
 * No brand, BIN or issuer is checked (creditCard.R6).
 */
final class CreditCard
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A[0-9]{12,19}\z/';

    /**
     * Whether the value is 12 to 19 digits whose Luhn sum is a multiple of ten (creditCard.R1 to R4). Never throws for
     * the value: a bad value is false (creditCard.R7).
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::luhnOk($s);
    }

    /** Every second digit from the right is doubled, and 9 is taken off a doubled digit above 9 (creditCard.R4). */
    private static function luhnOk(string $digits): bool
    {
        $sum = 0;
        foreach (\str_split(\strrev($digits)) as $i => $char) {
            $d = (int) $char;
            if ($i % 2 === 1) {
                $d *= 2;
                $d = $d > 9 ? $d - 9 : $d;
            }
            $sum += $d;
        }

        return $sum % 10 === 0;
    }
}
