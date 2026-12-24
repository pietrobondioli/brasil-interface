<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Uf;

/**
 * State registration, inscricao estadual, for SP only (ie.R1 to ie.R8). Other UFs have no rules here yet.
 *
 * Text arguments are `string`: under `strict_types`, a value that is not a string raises `\TypeError` before the function runs (C-NORM-1).
 */
final class Ie
{
    private const SEPARATORS = '.-/ ';
    private const PATTERN = '/\AP?[0-9]{12}\z/';
    private const COMMERCIAL_MASK = 'ddd.ddd.ddd.ddd';
    private const RURAL_MASK = 'd-dddddddd.d/ddd';
    private const W1 = [1, 3, 4, 5, 6, 7, 8, 10];
    private const W2 = [3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2];

    /**
     * Whether the value is a state registration of SP with its check digit right. `mode` changes nothing for SP (ie.R8).
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes
     * @throws BrasilInterfaceException unsupported when `uf` is not SP
     */
    public static function isValid(string $value, string $uf, Mode $mode = Mode::Permissive): bool
    {
        self::requireSupported('ie.isValid', $uf);
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN, upper: true);

        return $s !== null && self::checkDigitsOk($s);
    }

    /**
     * The SP state registration with its mask.
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes
     * @throws BrasilInterfaceException unsupported when `uf` is not SP
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function format(string $value, string $uf): string
    {
        self::requireSupported('ie.format', $uf);
        $s = Normalise::canonicalOrThrow('ie.format', $value, self::SEPARATORS, self::PATTERN, 'ie.R2', upper: true);

        return Digits::mask(\strlen($s) === 12 ? self::COMMERCIAL_MASK : self::RURAL_MASK, $s);
    }

    /**
     * The SP state registration, without separators.
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes
     * @throws BrasilInterfaceException unsupported when `uf` is not SP
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function parse(string $value, string $uf): string
    {
        self::requireSupported('ie.parse', $uf);

        return Normalise::canonicalOrThrow('ie.parse', $value, self::SEPARATORS, self::PATTERN, 'ie.R2', upper: true);
    }

    /**
     * A valid SP state registration, commercial form (ie.R10). Test data only: it can belong to a real company.
     * Without `uf`, draws a supported UF (SP today).
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes
     * @throws BrasilInterfaceException unsupported when `uf` is not SP
     */
    public static function generate(?string $uf = null, bool $formatted = false): string
    {
        if ($uf !== null) {
            self::requireSupported('ie.generate', $uf);
        }
        $head = Digits::random(8, Digits::DIGITS);
        $s = $head . self::digit($head, self::W1) . Digits::random(2, Digits::DIGITS);
        $full = $s . self::digit($s, self::W2);

        return $formatted ? Digits::mask(self::COMMERCIAL_MASK, $full) : $full;
    }

    /** Only SP has rules (ie.R1). The UF is checked before the value is read (C-SIG-1, C-SIG-12). */
    private static function requireSupported(string $fn, string $uf): void
    {
        if (Uf::of($fn, $uf) !== 'SP') {
            throw new BrasilInterfaceException(ErrorKind::Unsupported, $fn, "{$fn}: only SP has rules", rule: 'ie.R1');
        }
    }

    /**
     * The last digit of the weighted sum mod 11, so remainder 10 gives 0 (ie.R3 to ie.R5).
     *
     * @param list<int> $weights
     */
    private static function digit(string $chars, array $weights): int
    {
        return (Digits::weightedSum($chars, $weights) % 11) % 10;
    }

    /** Commercial: both check digits (ie.R3, R4). Rural producer: the digit after the P (ie.R5). */
    private static function checkDigitsOk(string $s): bool
    {
        if (\strlen($s) === 12) {
            return self::digit($s, self::W1) === Digits::value($s, 8)
                && self::digit($s, self::W2) === Digits::value($s, 11);
        }

        return self::digit(\substr($s, 1), self::W1) === Digits::value($s, 9);
    }
}
