<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\PhoneData;
use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Random;

/**
 * Brazilian phone numbers: a DDD from the table, then the subscriber (phone.R1 to phone.R12). `generate()` returns test data only.
 *
 * A value that is not a string raises the native `\TypeError` under strict types (C-NORM-1).
 */
final class Phone
{
    // Separators (C-NORM-3): parentheses, hyphen and space. `+` is never a separator (phone.R2).
    private const SEPARATORS = '() -';
    private const PATTERN = '/\A[0-9]{10,11}\z/';
    private const FIXED_MASK = 'dd dddd-dddd';
    private const MOBILE_MASK = 'dd ddddd-dddd';
    private const MOBILE_FIRST = '789';
    private const FIXED_FIRST = '23456';

    /**
     * Whether the value is a DDD from the table with a subscriber number of the right shape (phone.R1 to R6, R8).
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && \array_key_exists(\substr($s, 0, 2), PhoneData::AREA_CODES) && self::subscriberOk($s);
    }

    /**
     * `DD NNNN-NNNN` for a fixed number, `DD NNNNN-NNNN` for a mobile one. Checks the shape and the subscriber rule only,
     * not the DDD (phone.R10).
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape or subscriber number
     */
    public static function format(string $value): string
    {
        $s = self::requireShape('phone.format', $value);
        if (!self::subscriberOk($s)) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                'phone.format',
                'phone.format: subscriber shape is wrong',
                rule: \strlen($s) === 11 ? 'phone.R4' : 'phone.R5',
            );
        }

        return self::mask($s);
    }

    /**
     * Removes a leading `+55` and the blanks after it (phone.R9). Any other value comes back trimmed and unchanged.
     *
     * @throws BrasilInterfaceException invalid_input when the value is empty, or nothing is left after `+55`
     */
    public static function removeInternationalDialingCode(string $value): string
    {
        $t = Normalise::bounded($value) ?? '';
        $rest = \str_starts_with($t, '+55') ? Normalise::trim(\substr($t, 3)) : $t;
        if ($rest === '') {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                'phone.removeInternationalDialingCode',
                'phone.removeInternationalDialingCode: value is empty, or nothing is left after +55',
                rule: 'phone.R9',
            );
        }

        return $rest;
    }

    /**
     * A random mobile number: a DDD from the table and a subscriber starting with 9 (phone.R12). Test data only: a generated
     * number can belong to a real person.
     *
     * @param bool $formatted return the masked form
     */
    public static function generate(bool $formatted = false): string
    {
        $ddds = \array_keys(PhoneData::AREA_CODES);
        $s = (string) $ddds[Random::int(0, \count($ddds) - 1)] . '9' . Digits::random(8, Digits::DIGITS);

        return $formatted ? self::mask($s) : $s;
    }

    /** The canonical form, or invalid_input naming phone.R2 for a `+` and phone.R1 for any other shape error. */
    private static function requireShape(string $fn, string $value): string
    {
        $rule = \str_contains($value, '+') ? 'phone.R2' : 'phone.R1';

        return Normalise::canonicalOrThrow($fn, $value, self::SEPARATORS, self::PATTERN, $rule);
    }

    /** The subscriber rule of the canonical form: 9 digits starting 7 to 9 (phone.R4), or 8 digits starting 2 to 6 (phone.R5). */
    private static function subscriberOk(string $s): bool
    {
        return \strlen($s) === 11 ? \str_contains(self::MOBILE_FIRST, $s[2]) : \str_contains(self::FIXED_FIRST, $s[2]);
    }

    /** The display mask: `DD NNNN-NNNN` for a fixed number, `DD NNNNN-NNNN` for a mobile one (phone.R10). */
    private static function mask(string $s): string
    {
        return Digits::mask(\strlen($s) === 10 ? self::FIXED_MASK : self::MOBILE_MASK, $s);
    }
}
