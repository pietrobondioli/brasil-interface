<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * GTIN, the barcode number: 8, 12, 13 or 14 digits, the last one a check digit (gtin.R1 to gtin.R5).
 */
final class Gtin
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A(?:[0-9]{8}|[0-9]{12,14})\z/';

    /** Whether the value has 8, 12, 13 or 14 digits and the right check digit (gtin.R1 to gtin.R4). Never throws for the value. */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::checkDigit(\substr($s, 0, -1)) === \substr($s, -1);
    }

    /**
     * The type from the length, the canonical digits and the check digit of a valid GTIN.
     *
     * @throws BrasilInterfaceException invalid_input for a wrong length (gtin.R1), invalid_check_digit for a wrong
     *                                  check digit (gtin.R3)
     */
    public static function getInfo(string $value): GtinInfo
    {
        $s = Normalise::canonicalOrThrow('gtin.getInfo', $value, self::SEPARATORS, self::PATTERN, 'gtin.R1');
        $digit = \substr($s, -1);
        if (self::checkDigit(\substr($s, 0, -1)) !== $digit) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidCheckDigit,
                'gtin.getInfo',
                'gtin.getInfo: wrong check digit',
                rule: 'gtin.R3',
            );
        }

        return new GtinInfo('GTIN-' . \strlen($s), $s, $digit);
    }

    /** Weights 3 and 1 counting from the right, the digit next to the check digit first, then (10 - S mod 10) mod 10 (gtin.R2, R3). */
    private static function checkDigit(string $data): string
    {
        $n = \strlen($data);
        $sum = 0;
        for ($i = 0; $i < $n; $i++) {
            $sum += Digits::value($data, $i) * (($n - $i) % 2 === 1 ? 3 : 1);
        }

        return (string) ((10 - $sum % 10) % 10);
    }
}
