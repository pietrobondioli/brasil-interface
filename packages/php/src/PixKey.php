<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\PixKeyData;
use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * Pix key by format only: phone, e-mail, CPF, CNPJ or random key (pixKey.R1 to R9). DEC-302 to DEC-304.
 */
final class PixKey
{
    private const PHONE = '/\A\+55[1-9]{2}9[0-9]{8}\z/';
    /** DEC-304: printable ASCII with no space; the "@" is checked by R9 on its own. */
    private const EMAIL = '/\A[\x21-\x7E]+\z/';
    private const EMAIL_MAX = 77;
    private const CPF = '/\A[0-9]{11}\z/';
    private const CNPJ = '/\A[0-9A-Z]{14}\z/';
    private const RANDOM = '/\A[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\z/';
    private const CPF_DV1 = [10, 9, 8, 7, 6, 5, 4, 3, 2];
    private const CPF_DV2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2];
    private const CNPJ_DV1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    private const CNPJ_DV2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

    /**
     * Whether the value is a Pix key of one of the five types, by format (pixKey.R1 to R9). Never raises for a value.
     */
    public static function isValid(string $value): bool
    {
        [$type] = self::reading($value);

        return $type !== null;
    }

    /**
     * The type of a Pix key that is valid by format.
     *
     * @throws BrasilInterfaceException invalid_input, with the rule the value fails, when it is not a Pix key
     */
    public static function getInfo(string $value): PixKeyInfo
    {
        [$type, $rule] = self::reading($value);
        if ($type === null) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                'pixKey.getInfo',
                'pixKey.getInfo: the value is not a Pix key',
                rule: $rule,
            );
        }

        return new PixKeyInfo($type);
    }

    /**
     * The type of the value when it passes its format, or the rule it fails (R1 to R6, R9).
     *
     * @return array{?string, ?string} the type and null, or null and the failed rule
     */
    private static function reading(string $value): array
    {
        $s = Normalise::bounded($value);
        if ($s === null) {
            return self::reject('pixKey.R1');
        }
        if (\str_starts_with($s, '+')) {
            $ddd = \substr($s, 3, 2);
            $ok = \preg_match(self::PHONE, $s) === 1 && \in_array($ddd, \array_column(PixKeyData::AREA_CODES, 0), true);

            return $ok ? self::accept('phone') : self::reject('pixKey.R2');
        }
        if (\str_contains($s, '@')) {
            return self::emailReading($s);
        }

        return match (\mb_strlen($s, 'UTF-8')) {
            11 => self::cpfOk($s) ? self::accept('cpf') : self::reject('pixKey.R4'),
            14 => self::cnpjOk($s) ? self::accept('cnpj') : self::reject('pixKey.R5'),
            36 => \preg_match(self::RANDOM, $s) === 1 ? self::accept('random') : self::reject('pixKey.R6'),
            default => self::reject('pixKey.R1'),
        };
    }

    /**
     * R3, R9: exactly one "@" with a part on each side, then printable ASCII of at most 77 characters.
     *
     * @return array{?string, ?string}
     */
    private static function emailReading(string $s): array
    {
        $parts = \explode('@', $s);
        if (\count($parts) !== 2 || \in_array('', $parts, true)) {
            return self::reject('pixKey.R9');
        }
        if (\preg_match(self::EMAIL, $s) === 1 && \strlen($s) <= self::EMAIL_MAX) {
            return self::accept('email');
        }

        return self::reject('pixKey.R3');
    }

    /** @return array{string, null} */
    private static function accept(string $type): array
    {
        return [$type, null];
    }

    /** @return array{null, string} */
    private static function reject(string $rule): array
    {
        return [null, $rule];
    }

    /** R4: 11 digits, not all the same, with the two check digits of a CPF (pixKey.R3 to R5). DEC-303. */
    private static function cpfOk(string $s): bool
    {
        return \preg_match(self::CPF, $s) === 1
            && !Digits::allSame($s)
            && Digits::mod11(Digits::weightedSum(\substr($s, 0, 9), self::CPF_DV1)) === Digits::value($s, 9)
            && Digits::mod11(Digits::weightedSum(\substr($s, 0, 10), self::CPF_DV2)) === Digits::value($s, 10);
    }

    /** R5: 14 characters `0-9` and `A-Z`, with the two check digits of a CNPJ (pixKey.R5, R6). DEC-303. */
    private static function cnpjOk(string $s): bool
    {
        return \preg_match(self::CNPJ, $s) === 1
            && Digits::mod11(Digits::weightedSum(\substr($s, 0, 12), self::CNPJ_DV1)) === Digits::value($s, 12)
            && Digits::mod11(Digits::weightedSum(\substr($s, 0, 13), self::CNPJ_DV2)) === Digits::value($s, 13);
    }
}
