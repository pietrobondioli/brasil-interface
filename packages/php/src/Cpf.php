<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\CpfData;
use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Steps;

/**
 * CPF, the individual taxpayer number (cpf.R1 to cpf.R11). `generate()` returns test data only.
 *
 * Text arguments are `string`: under `strict_types`, a value that is not a string raises `\TypeError` before the function runs (C-NORM-1).
 */
final class Cpf
{
    private const SEPARATORS = ' .-';
    private const PATTERN = '/\A[0-9]{11}\z/';
    private const MASK = 'ddd.ddd.ddd-dd';
    private const W1 = [10, 9, 8, 7, 6, 5, 4, 3, 2];
    private const W2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2];

    /**
     * Whether the value is a CPF with both check digits right and not all one digit (cpf.R3 to R5).
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::valid($s);
    }

    /**
     * The CPF with its mask, `000.000.000-00`. `obfuscate` hides the first three digits and the last two.
     *
     * @param bool $obfuscate hide the digits that identify the holder
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function format(string $value, bool $obfuscate = false): string
    {
        $s = Normalise::canonicalOrThrow('cpf.format', $value, self::SEPARATORS, self::PATTERN, 'cpf.R1', steps: new Steps('cpf.R2', 'cpf.R1', 'cpf.R1'));
        if ($obfuscate) {
            $s = '***' . \substr($s, 3, 6) . '**';
        }

        return Digits::mask(self::MASK, $s);
    }

    /**
     * The eleven digits of a CPF, without separators.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function parse(string $value): string
    {
        return Normalise::canonicalOrThrow('cpf.parse', $value, self::SEPARATORS, self::PATTERN, 'cpf.R1', steps: new Steps('cpf.R2', 'cpf.R1', 'cpf.R1'));
    }

    /**
     * A random valid CPF. Test data only.
     *
     * @param bool $formatted return the masked form
     */
    public static function generate(bool $formatted = false): string
    {
        do {
            $s = self::build();
        } while (!self::valid($s));

        return $formatted ? Digits::mask(self::MASK, $s) : $s;
    }

    /**
     * Fiscal region of a valid CPF (cpf.R6).
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape or all digits are the same
     * @throws BrasilInterfaceException invalid_check_digit when the check digits do not match
     */
    public static function getInfo(string $value): CpfInfo
    {
        $s = Normalise::canonicalOrThrow('cpf.getInfo', $value, self::SEPARATORS, self::PATTERN, 'cpf.R1', steps: new Steps('cpf.R2', 'cpf.R1', 'cpf.R1'));
        if (Digits::allSame($s)) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, 'cpf.getInfo', 'cpf.getInfo: all digits the same', rule: 'cpf.R5');
        }
        $wrong = self::wrongDigitRule($s);
        if ($wrong !== null) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidCheckDigit,
                'cpf.getInfo',
                'cpf.getInfo: check digits do not match',
                rule: $wrong,
            );
        }

        return new CpfInfo($s[8], CpfData::REGIONS[$s[8]]);
    }

    /** Both check digits match (R3, R4) and the value is not all one digit (R5). */
    private static function valid(string $s): bool
    {
        return !Digits::allSame($s) && self::checkDigitsOk($s);
    }

    /** The rule of the first check digit that is wrong (R3, R4), or null when both match. */
    private static function wrongDigitRule(string $s): ?string
    {
        if (Digits::mod11(Digits::weightedSum($s, self::W1)) !== Digits::value($s, 9)) {
            return 'cpf.R3';
        }
        if (Digits::mod11(Digits::weightedSum($s, self::W2)) !== Digits::value($s, 10)) {
            return 'cpf.R4';
        }

        return null;
    }

    private static function checkDigitsOk(string $s): bool
    {
        return self::wrongDigitRule($s) === null;
    }

    private static function build(): string
    {
        $base = Digits::random(9, Digits::DIGITS);
        $dv1 = Digits::mod11(Digits::weightedSum($base, self::W1));
        $dv2 = Digits::mod11(Digits::weightedSum($base . $dv1, self::W2));

        return $base . $dv1 . $dv2;
    }
}
