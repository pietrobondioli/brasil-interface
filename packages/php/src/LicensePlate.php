<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * Vehicle plate, Mercosul or the old format (licensePlate.R1 to licensePlate.R13). It has no check digit.
 * `generate()` returns test data only: the plate may belong to a vehicle.
 */
final class LicensePlate
{
    private const SEPARATORS = ' -';
    /** Either format, checked after the ASCII fold (licensePlate.R4, R5). */
    private const SHAPE = '/\A(?:[A-Z]{3}[0-9][A-Z][0-9]{2}|[A-Z]{3}[0-9]{4})\z/';
    /** The Mercosul format `LLLNLNN`: a letter in position 5 (licensePlate.R4). */
    private const MERCOSUL = '/\A[A-Z]{3}[0-9][A-Z][0-9]{2}\z/';
    private const LEGACY_MASK = 'ddd-dddd';
    private const LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
    /** The rule of each failed check (C-ERR-3): a mark is licensePlate.R2, a letter or a digit of another script R3. */
    private const RULES = ['length' => 'licensePlate.R1', 'mark' => 'licensePlate.R2', 'letter' => 'licensePlate.R3', 'shape' => 'licensePlate.R4'];

    /**
     * Whether the value is a plate in either format (licensePlate.R1 to R7).
     */
    public static function isValid(string $value): bool
    {
        return Normalise::canonical($value, self::SEPARATORS, self::SHAPE, upper: true) !== null;
    }

    /**
     * The plate with its mask: `AAA-1234` for the old format. A Mercosul plate has no mask, so it comes back as it is.
     *
     * @throws BrasilInterfaceException invalid_input when the value is neither format (licensePlate.R1 to R4)
     */
    public static function format(string $value): string
    {
        $s = self::plate('licensePlate.format', $value);

        return self::formatOf($s) === PlateFormat::Mercosul ? $s : Digits::mask(self::LEGACY_MASK, $s);
    }

    /**
     * The canonical 7-character form of a plate valid under licensePlate.R6, with no mask (licensePlate.R14).
     *
     * @throws BrasilInterfaceException invalid_input when the value is neither format (licensePlate.R1 to R4)
     */
    public static function parse(string $value): string
    {
        return self::plate('licensePlate.parse', $value);
    }

    /**
     * The format of a valid plate (licensePlate.R9).
     *
     * @throws BrasilInterfaceException invalid_input when the value is neither format (licensePlate.R1 to R4)
     */
    public static function getFormat(string $value): LicensePlateFormat
    {
        return new LicensePlateFormat(self::formatOf(self::plate('licensePlate.getFormat', $value))->value);
    }

    /**
     * The Mercosul form of a plate. In an old-format plate, position 5 turns from a digit into a letter: 0 is A, 9 is J
     * (licensePlate.R10). A Mercosul plate comes back unchanged (licensePlate.R11).
     *
     * @throws BrasilInterfaceException invalid_input when the value is neither format (licensePlate.R1 to R4)
     */
    public static function convertToMercosul(string $value): string
    {
        $s = self::plate('licensePlate.convertToMercosul', $value);
        if (self::formatOf($s) === PlateFormat::Mercosul) {
            return $s;
        }

        return \substr($s, 0, 4) . \chr(\ord('A') + Digits::value($s, 4)) . \substr($s, 5);
    }

    /**
     * A random plate in the chosen format. Test data only. Each letter and digit is drawn on its own (licensePlate.R13).
     *
     * @param bool        $formatted   return the masked form (old format `AAA-1234`; Mercosul has no mask)
     * @param PlateFormat $plateFormat `mercosul` (default) or `legacy`
     */
    public static function generate(bool $formatted = false, PlateFormat $plateFormat = PlateFormat::Mercosul): string
    {
        $s = self::draw($plateFormat === PlateFormat::Mercosul ? 'LLLDLDD' : 'LLLDDDD');

        return $formatted && $plateFormat === PlateFormat::Legacy ? Digits::mask(self::LEGACY_MASK, $s) : $s;
    }

    /** The canonical plate, or invalid_input naming the rule of the first check the value fails. */
    private static function plate(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::SHAPE, upper: true)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::RULES[Normalise::failedCheck($value, self::SEPARATORS, 'A-Z0-9', 7, upper: true)],
            );
    }

    /** Mercosul when position 5 is a letter (licensePlate.R4), else the old format (licensePlate.R5). */
    private static function formatOf(string $canonical): PlateFormat
    {
        return \preg_match(self::MERCOSUL, $canonical) === 1 ? PlateFormat::Mercosul : PlateFormat::Legacy;
    }

    /** Each `L` is a random letter and each `D` a random digit. */
    private static function draw(string $shape): string
    {
        $s = '';
        foreach (\str_split($shape) as $slot) {
            $s .= Digits::random(1, $slot === 'L' ? self::LETTERS : Digits::DIGITS);
        }

        return $s;
    }
}
