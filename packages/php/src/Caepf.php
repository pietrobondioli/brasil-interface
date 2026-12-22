<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * CAEPF, the rural producer registration (caepf.R1 to caepf.R8): 14 digits, the first nine are a CPF base and the
 * last two are check digits. It has no generator.
 */
final class Caepf
{
    private const SEPARATORS = './- ';
    private const PATTERN = '/\A[0-9]{14}\z/';
    private const MASK = 'ddd.ddd.ddd/ddd-dd';
    private const W1 = [6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9];
    private const W2 = [5, 6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9];
    /** The rule of each failed check (C-ERR-3): a length is caepf.R1, any other character caepf.R2. */
    private const RULES = ['length' => 'caepf.R1', 'mark' => 'caepf.R2', 'letter' => 'caepf.R2', 'shape' => 'caepf.R1'];

    /**
     * Whether the value has the shape and both check digits of a CAEPF (caepf.R1 to caepf.R6).
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::checkDigitsOk($s);
    }

    /**
     * The CAEPF with its mask, `XXX.XXX.XXX/XXX-XX`. The check digits are not checked (caepf.R7).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not 14 digits (caepf.R1, caepf.R2)
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::canonical('caepf.format', $value));
    }

    /**
     * The 14-digit canonical form. The check digits are not checked (caepf.R8).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not 14 digits (caepf.R1, caepf.R2)
     */
    public static function parse(string $value): string
    {
        return self::canonical('caepf.parse', $value);
    }

    /** The canonical CAEPF, or invalid_input naming the rule of the first check the value fails. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::RULES[Normalise::failedCheck($value, self::SEPARATORS, '0-9', 14)],
            );
    }

    /** DV1 and DV2 (caepf.R4, R5), then the last two digits (caepf.R6). */
    private static function checkDigitsOk(string $s): bool
    {
        $dv1 = self::digit($s, self::W1);
        $dv2 = self::digit(\substr($s, 0, 12) . $dv1, self::W2);

        return (int) \substr($s, 12) === ($dv1 * 10 + $dv2 + 12) % 100;
    }

    /**
     * Remainder 10 gives 0 (caepf.R4, R5).
     *
     * @param list<int> $weights
     */
    private static function digit(string $chars, array $weights): int
    {
        return (Digits::weightedSum($chars, $weights) % 11) % 10;
    }
}
