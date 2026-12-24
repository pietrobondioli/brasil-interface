<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Steps;

/**
 * CEI, the construction registration that CNO replaced (cei.R1 to cei.R5): 12 digits, the last one a check digit.
 * It has no generator.
 */
final class Cei
{
    private const SEPARATORS = './- ';
    private const PATTERN = '/\A[0-9]{12}\z/';
    private const MASK = 'dd.ddd.ddddd/dd';
    private const W = [7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4];

    /**
     * Whether the value has the shape and the check digit of a CEI (cei.R1 to cei.R3).
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::checkDigitOk($s);
    }

    /**
     * The CEI with its mask, `XX.XXX.XXXXX/XX`. The check digit is not checked (cei.R4).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not 12 digits (cei.R1, cei.R2)
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::canonical('cei.format', $value));
    }

    /**
     * The 12-digit canonical form. The check digit is not checked (cei.R5).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not 12 digits (cei.R1, cei.R2)
     */
    public static function parse(string $value): string
    {
        return self::canonical('cei.parse', $value);
    }

    /** The canonical CEI, or invalid_input naming the rule of the first check the value fails. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonicalOrThrow($fn, $value, self::SEPARATORS, self::PATTERN, 'cei.R1', steps: new Steps('cei.R2', 'cei.R2', 'cei.R1'));
    }

    /** The tens and units digits of the weighted sum, added, then the complement to ten (cei.R3). */
    private static function checkDigitOk(string $s): bool
    {
        $sum = Digits::weightedSum($s, self::W);
        $t = \intdiv($sum, 10) % 10 + $sum % 10;

        return (10 - $t % 10) % 10 === Digits::value($s, 11);
    }
}
