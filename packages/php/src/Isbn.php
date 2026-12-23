<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * ISBN-13: 13 digits with the prefix 978 or 979 and a check digit (isbn.R1 to isbn.R5). ISBN-10 is out (DEC-115).
 */
final class Isbn
{
    private const SEPARATORS = '- ';
    private const PATTERN = '/\A[0-9]{13}\z/';
    private const RULES = ['length' => 'isbn.R1', 'mark' => 'isbn.R2', 'letter' => 'isbn.R2', 'shape' => 'isbn.R1'];

    /** Whether the value is an ISBN-13 with a 978 or 979 prefix and the right check digit (isbn.R1 to R4). Never throws for the value. */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::prefixOk($s) && self::checkDigit($s) === $s[12];
    }

    /**
     * The 13 digits with no hyphens. Checks the prefix (R3), not the check digit (C-SIG-2).
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape (isbn.R1, isbn.R2) or a prefix other than 978 or 979 (isbn.R3)
     */
    public static function format(string $value): string
    {
        return self::checked('isbn.format', $value);
    }

    /**
     * The 13-digit canonical form. Checks the prefix (R3), not the check digit (C-SIG-2).
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape (isbn.R1, isbn.R2) or a prefix other than 978 or 979 (isbn.R3)
     */
    public static function parse(string $value): string
    {
        return self::checked('isbn.parse', $value);
    }

    /**
     * The canonical form, prefix and check digit of an ISBN-13.
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape or a prefix other than 978 or 979 (isbn.R3),
     *                                  invalid_check_digit for a wrong check digit (isbn.R4)
     */
    public static function getInfo(string $value): IsbnInfo
    {
        $s = self::canonical('isbn.getInfo', $value);
        if (!self::prefixOk($s)) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                'isbn.getInfo',
                'isbn.getInfo: prefix is not 978 or 979',
                rule: 'isbn.R3',
            );
        }
        if (self::checkDigit($s) !== $s[12]) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidCheckDigit,
                'isbn.getInfo',
                'isbn.getInfo: wrong check digit',
                rule: 'isbn.R4',
            );
        }

        return new IsbnInfo($s, \substr($s, 0, 3), $s[12]);
    }

    /** The canonical 13 digits, or invalid_input naming the rule of the first check the value fails. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::RULES[Normalise::failedCheck($value, self::SEPARATORS, '0-9', 13)],
            );
    }

    /** The canonical 13 digits, or invalid_input naming isbn.R3 for a prefix other than 978 or 979. */
    private static function checked(string $fn, string $value): string
    {
        $s = self::canonical($fn, $value);
        if (!self::prefixOk($s)) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: prefix is not 978 or 979", rule: 'isbn.R3');
        }

        return $s;
    }

    private static function prefixOk(string $s): bool
    {
        return \str_starts_with($s, '978') || \str_starts_with($s, '979');
    }

    /** The first 12 digits weighted 1 and 3 alternately from the left, then (10 - S mod 10) mod 10 (isbn.R4). */
    private static function checkDigit(string $s): string
    {
        $sum = 0;
        for ($i = 0; $i < 12; $i++) {
            $sum += Digits::value($s, $i) * ($i % 2 === 0 ? 1 : 3);
        }

        return (string) ((10 - $sum % 10) % 10);
    }
}
