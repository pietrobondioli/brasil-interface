<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Internal;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BrasilInterfaceApiException;

/** The UF and IBGE code arguments (C-NORM-2, C-NORM-9, ibge.R2). This package does not import the core. */
final class Text
{
    // Unicode White_Space (C-NORM-2), listed on purpose: PHP trim() keeps U+00A0 and strips NUL.
    private const TRIM = '/\A[\x{9}-\x{d}\x{20}\x{85}\x{a0}\x{1680}\x{2000}-\x{200a}\x{2028}\x{2029}\x{202f}\x{205f}\x{3000}]+|[\x{9}-\x{d}\x{20}\x{85}\x{a0}\x{1680}\x{2000}-\x{200a}\x{2028}\x{2029}\x{202f}\x{205f}\x{3000}]+\z/u';

    /** The value without the C-NORM-2 spaces at its ends, or an empty string when it is not a string. */
    public static function trimmed(mixed $value): string
    {
        return \is_string($value) ? (string) \preg_replace(self::TRIM, '', $value) : '';
    }

    /** C-NORM-1: a string that is valid UTF-8. A string with a lone surrogate or a stray byte is not a value. Not a string is left to the caller. */
    public static function wellFormed(mixed $value): bool
    {
        return !\is_string($value) || \preg_match('//u', $value) === 1;
    }

    // Byte mode, no /u. With /u, preg_match_all returns 0 for invalid UTF-8, so a long invalid value would pass the cap.
    // Here each byte outside a well-formed sequence counts as one, as Go's rune count does, so every client caps alike.
    private const CODE_POINT = '/[\x00-\x7F]|[\xC2-\xDF][\x80-\xBF]|\xE0[\xA0-\xBF][\x80-\xBF]|[\xE1-\xEC\xEE\xEF][\x80-\xBF]{2}|\xED[\x80-\x9F][\x80-\xBF]|\xF0[\x90-\xBF][\x80-\xBF]{2}|[\xF1-\xF3][\x80-\xBF]{3}|\xF4[\x80-\x8F][\x80-\xBF]{2}|[\x00-\xFF]/';

    /** C-NORM-8: at most 256 code points, counted before trim. A value that is not a string is left to the caller. */
    public static function withinCap(mixed $value): bool
    {
        return !\is_string($value) || (int) \preg_match_all(self::CODE_POINT, $value) <= 256;
    }

    /** The canonical UF (C-NORM-9), or invalid_argument naming the function. */
    public static function ufOf(string $fn, mixed $value): string
    {
        $code = self::trimmed($value);
        $uf = \strtoupper($code);
        if (\preg_match('/\A[A-Za-z]{2}\z/', $code) !== 1 || !\in_array($uf, self::UFS, true)) {
            throw BrasilInterfaceApiException::badArgument($fn, 'uf', 'C-NORM-9', 'uf is not one of the 27 codes');
        }

        return $uf;
    }

    /** A code of seven ASCII digits, or invalid_argument (ibge.R2). Text over 256 code points is invalid_argument first; text that is not UTF-8 is invalid_input (C-NORM-1, DEC-342, DEC-345). */
    public static function codeOf(string $fn, mixed $value): string
    {
        if (!self::withinCap($value)) {
            throw BrasilInterfaceApiException::badArgument($fn, 'code', 'ibge.R2', 'code is over 256 code points');
        }
        if (!self::wellFormed($value)) {
            throw new BrasilInterfaceApiException(ApiErrorKind::InvalidInput, $fn, "{$fn}: code is not valid text", rule: 'C-NORM-1', field: 'code');
        }
        $code = \str_replace(' ', '', self::trimmed($value));
        if (\preg_match('/\A[0-9]{7}\z/', $code) !== 1) {
            throw BrasilInterfaceApiException::badArgument($fn, 'code', 'ibge.R2', 'code is not 7 digits');
        }

        return $code;
    }

    private const UFS = [
        'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA',
        'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO',
    ];
}
