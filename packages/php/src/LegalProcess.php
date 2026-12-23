<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Steps;

/**
 * CNJ process numbers, `NNNNNNN-DD.AAAA.J.TR.OOOO` (legalProcess.R1 to legalProcess.R9). `generate()` returns test data only.
 *
 * A value that is not a string raises the native `\TypeError` under strict types (C-NORM-1).
 */
final class LegalProcess
{
    // Separators (C-NORM-3): hyphen, dot and space. `/` is not a separator.
    private const SEPARATORS = '-. ';
    private const PATTERN = '/\A[0-9]{20}\z/';
    private const MASK = 'ddddddd-dd.dddd.d.dd.dddd';

    /**
     * Whether the value is a CNJ number with correct check digits (legalProcess.R1 to R6).
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::valid($s);
    }

    /**
     * Formats as `NNNNNNN-DD.AAAA.J.TR.OOOO`. Checks the shape only, not the check digits (legalProcess.R8).
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, Normalise::canonicalOrThrow('legalProcess.format', $value, self::SEPARATORS, self::PATTERN, 'legalProcess.R1', steps: new Steps('legalProcess.R2', 'legalProcess.R1', 'legalProcess.R1')));
    }

    /**
     * The 20 digits, no separators (legalProcess.R10). Checks the shape only, not the check digits.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function parse(string $value): string
    {
        return Normalise::canonicalOrThrow('legalProcess.parse', $value, self::SEPARATORS, self::PATTERN, 'legalProcess.R1', steps: new Steps('legalProcess.R2', 'legalProcess.R1', 'legalProcess.R1'));
    }

    /**
     * Splits a valid number into its parts (legalProcess.R11). Never returns partial info.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape (legalProcess.R1)
     * @throws BrasilInterfaceException invalid_check_digit when the mod 97 check fails (legalProcess.R4)
     */
    public static function getInfo(string $value): LegalProcessInfo
    {
        $s = Normalise::canonicalOrThrow('legalProcess.getInfo', $value, self::SEPARATORS, self::PATTERN, 'legalProcess.R1', steps: new Steps('legalProcess.R2', 'legalProcess.R1', 'legalProcess.R1'));
        if (!self::valid($s)) {
            throw new BrasilInterfaceException(ErrorKind::InvalidCheckDigit, 'legalProcess.getInfo', 'legalProcess.getInfo: check digits do not match', rule: 'legalProcess.R4');
        }

        return new LegalProcessInfo(
            sequence: \substr($s, 0, 7),
            checkDigits: \substr($s, 7, 2),
            year: \substr($s, 9, 4),
            branch: \substr($s, 13, 1),
            court: \substr($s, 14, 2),
            unit: \substr($s, 16, 4),
        );
    }

    /**
     * A number with correct check digits (legalProcess.R3, R4): 18 random base digits, and DD is 98 minus the remainder of
     * the base followed by `00`. Test data only: a generated number can match a real case.
     *
     * @param bool $formatted return the masked form
     */
    public static function generate(bool $formatted = false): string
    {
        $base = Digits::random(18, Digits::DIGITS);
        $dd = \str_pad((string) (98 - self::mod97($base . '00')), 2, '0', \STR_PAD_LEFT);
        $s = \substr($base, 0, 7) . $dd . \substr($base, 7);

        return $formatted ? Digits::mask(self::MASK, $s) : $s;
    }

    /** Mod 97 of a digit string, one digit at a time, so the number never leaves integer range. */
    private static function mod97(string $digits): int
    {
        $r = 0;
        for ($i = 0; $i < \strlen($digits); $i++) {
            $r = ($r * 10 + Digits::value($digits, $i)) % 97;
        }

        return $r;
    }

    /** The check (legalProcess.R4): NNNNNNN AAAA J TR OOOO DD read as one number, mod 97 equals 1. */
    private static function valid(string $s): bool
    {
        return self::mod97(\substr($s, 0, 7) . \substr($s, 9) . \substr($s, 7, 2)) === 1;
    }
}
