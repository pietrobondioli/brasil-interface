<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * NF-e access key, the 44 characters of NF-e, NFC-e and the other ENCAT documents (nfeKey.R1 to nfeKey.R9). From July
 * 2026 the first 12 characters of the issuer CNPJ root may be letters. It has no generator.
 */
final class NfeKey
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A[0-9]{6}[A-Z0-9]{12}[0-9]{26}\z/';
    private const MASK = 'dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd';
    /** The rule of each failed check (C-ERR-3): a length is nfeKey.R1, a symbol nfeKey.R2, a letter or digit at a wrong position nfeKey.R4. */
    private const RULES = ['length' => 'nfeKey.R1', 'mark' => 'nfeKey.R2', 'letter' => 'nfeKey.R4', 'shape' => 'nfeKey.R4'];

    /**
     * Whether the value is an NF-e access key: the layout (nfeKey.R1 to R4) and the check digit (R5) are right.
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN, upper: true);

        return $s !== null && self::checkDigitOk($s);
    }

    /**
     * The key in groups of four, `dddd dddd ... dddd`. The check digit is not checked (nfeKey.R8).
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape (nfeKey.R1, R2, R4)
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::canonical('nfeKey.format', $value));
    }

    /**
     * The 44-character canonical form. The check digit is not checked (nfeKey.R9).
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape (nfeKey.R1, R2, R4)
     */
    public static function parse(string $value): string
    {
        return self::canonical('nfeKey.parse', $value);
    }

    /**
     * The fields of a valid NF-e access key (nfeKey.R6, R7).
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape (nfeKey.R1, R2, R4)
     * @throws BrasilInterfaceException invalid_check_digit when the check digit does not match (nfeKey.R5)
     */
    public static function getInfo(string $value): NfeKeyInfo
    {
        $s = self::canonical('nfeKey.getInfo', $value);
        if (!self::checkDigitOk($s)) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidCheckDigit,
                'nfeKey.getInfo',
                'nfeKey.getInfo: check digit does not match',
                rule: 'nfeKey.R5',
            );
        }

        return new NfeKeyInfo(
            uf: \substr($s, 0, 2),
            yearMonth: '20' . \substr($s, 2, 2) . '-' . \substr($s, 4, 2),
            issuer: \substr($s, 6, 14),
            model: \substr($s, 20, 2),
            series: \substr($s, 22, 3),
            number: \substr($s, 25, 9),
            emissionType: $s[34],
            numericCode: \substr($s, 35, 8),
            checkDigit: $s[43],
        );
    }

    /** The canonical key, or invalid_input naming the rule of the first check the value fails. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN, upper: true)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::RULES[Normalise::failedCheck($value, self::SEPARATORS, 'A-Z0-9', 44, upper: true)],
            );
    }

    /** The check digit (position 44) is the key check digit of the first 43 characters (nfeKey.R5). */
    private static function checkDigitOk(string $s): bool
    {
        return Digits::keyCheckDigit(\substr($s, 0, 43)) === Digits::value($s, 43);
    }
}
