<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * NFS-e access key, the 50 characters of a national NFS-e (nfseKey.R1 to nfseKey.R8). Position 9 says whether the
 * issuer is a CPF or a CNPJ, and the check digit is the NF-e method. It has no generator.
 */
final class NfseKey
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A[0-9]{9}[A-Z0-9]{12}[0-9]{19}[A-Z0-9]{9}[0-9]\z/';
    /** The rule of each failed check (C-ERR-3): a length is nfseKey.R1, a symbol nfseKey.R2, a letter or digit at a wrong position nfseKey.R4. */
    private const RULES = ['length' => 'nfseKey.R1', 'mark' => 'nfseKey.R2', 'letter' => 'nfseKey.R4', 'shape' => 'nfseKey.R4'];

    /**
     * Whether the value is an NFS-e access key: the layout (nfseKey.R1 to R4), the federal identifier (R5) and the check
     * digit (R8) are right.
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN, upper: true);

        return $s !== null && self::federalIdOk($s) && self::checkDigitOk($s);
    }

    /**
     * The 50-character canonical form. The check digit is not checked (nfseKey.R11).
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape or federal identifier (nfseKey.R1, R2, R4, R5)
     */
    public static function parse(string $value): string
    {
        return self::shape('nfseKey.parse', $value);
    }

    /**
     * The fields of a valid NFS-e access key (nfseKey.R9, R10).
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape or federal identifier (nfseKey.R1, R2, R4, R5)
     * @throws BrasilInterfaceException invalid_check_digit when the check digit does not match (nfseKey.R8)
     */
    public static function getInfo(string $value): NfseKeyInfo
    {
        $s = self::shape('nfseKey.getInfo', $value);
        if (!self::checkDigitOk($s)) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidCheckDigit,
                'nfseKey.getInfo',
                'nfseKey.getInfo: check digit does not match',
                rule: 'nfseKey.R8',
            );
        }

        return new NfseKeyInfo(
            municipalityCode: \substr($s, 0, 7),
            environment: $s[7],
            federalIdKind: $s[8],
            federalId: \substr($s, 9, 14),
            number: \substr($s, 23, 13),
            yearMonth: '20' . \substr($s, 36, 2) . '-' . \substr($s, 38, 2),
            series: \substr($s, 40, 5),
            randomCode: \substr($s, 45, 4),
            checkDigit: $s[49],
        );
    }

    /** The canonical key, with its federal identifier checked (R5), or invalid_input naming the rule that fails. */
    private static function shape(string $fn, string $value): string
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN, upper: true)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::RULES[Normalise::failedCheck($value, self::SEPARATORS, 'A-Z0-9', 50, upper: true)],
            );
        if (!self::federalIdOk($s)) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: the federal identifier has the wrong shape",
                rule: 'nfseKey.R5',
            );
        }

        return $s;
    }

    /**
     * Position 9 is 1 (CPF: `000` at 10-12, digits at 13-23) or 2 (CNPJ: nothing more, the letters and digits of 10-23
     * are already allowed by the shape). Any other value is wrong (nfseKey.R5).
     */
    private static function federalIdOk(string $s): bool
    {
        return match ($s[8]) {
            '1' => \substr($s, 9, 3) === '000' && \preg_match('/\A[0-9]{11}\z/', \substr($s, 12, 11)) === 1,
            '2' => true,
            default => false,
        };
    }

    /** The check digit (position 50) is the key check digit of the first 49 characters (nfseKey.R8). */
    private static function checkDigitOk(string $s): bool
    {
        return Digits::keyCheckDigit(\substr($s, 0, 49)) === Digits::value($s, 49);
    }
}
