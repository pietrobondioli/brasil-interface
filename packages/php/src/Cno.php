<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * CNO, the Cadastro Nacional de Obras number of a construction work (cno.R1 to cno.R5): 12 digits, the last one a check
 * digit, kept from the CEI. It has no generator.
 */
final class Cno
{
    private const SEPARATORS = './- ';
    private const PATTERN = '/\A[0-9]{12}\z/';
    private const MASK = 'dd.ddd.ddddd/dd';
    private const W = [7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4];
    /** The rule of each failed check (C-ERR-3): a length is cno.R1, any other character cno.R2. */
    private const RULES = ['length' => 'cno.R1', 'mark' => 'cno.R2', 'letter' => 'cno.R2', 'shape' => 'cno.R1'];

    /**
     * Whether the value has the shape and the check digit of a CNO (cno.R1 to cno.R3).
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::checkDigitOk($s);
    }

    /**
     * The CNO with its mask, `XX.XXX.XXXXX/XX`. The check digit is not checked (cno.R4).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not 12 digits (cno.R1, cno.R2)
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::canonical('cno.format', $value));
    }

    /**
     * The 12-digit canonical form. The check digit is not checked (cno.R5).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not 12 digits (cno.R1, cno.R2)
     */
    public static function parse(string $value): string
    {
        return self::canonical('cno.parse', $value);
    }

    /** The canonical CNO, or invalid_input naming the rule of the first check the value fails. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::RULES[Normalise::failedCheck($value, self::SEPARATORS, '0-9', 12)],
            );
    }

    /** The tens and units digits of the weighted sum, added, then the complement to ten (cno.R3). */
    private static function checkDigitOk(string $s): bool
    {
        $sum = Digits::weightedSum($s, self::W);
        $t = \intdiv($sum, 10) % 10 + $sum % 10;

        return (10 - $t % 10) % 10 === Digits::value($s, 11);
    }
}
