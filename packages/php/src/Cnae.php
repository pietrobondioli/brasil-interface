<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\CnaeData;
use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * CNAE, the economic activity subclass: seven digits, shown as NNNN-N/NN. `get()` reads the 1,332 codes of the table;
 * `isValid()` is true when `get()` finds one.
 */
final class Cnae
{
    /** Seven digits, or the printed form; spaces are dropped anywhere (C-NORM-3). */
    private const PATTERN = '/\A(?:[0-9]{7}|[0-9]{4}-[0-9]\/[0-9]{2})\z/';
    private const MASK = 'dddd-d/dd';

    /** @var array<array-key, string>|null the description of each code, built on first use */
    private static ?array $descriptions = null;

    /**
     * Whether the value is one of the 1,332 codes of the table (cnae.R2).
     */
    public static function isValid(string $value): bool
    {
        return self::get($value) !== null;
    }

    /**
     * The code as `NNNN-N/NN` (cnae.R5).
     *
     * @throws BrasilInterfaceException invalid_input when the value breaks cnae.R1 or cnae.R3
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::digits('cnae.format', $value));
    }

    /**
     * The seven-digit canonical form. The table is not checked (cnae.R3).
     *
     * @throws BrasilInterfaceException invalid_input when the value breaks cnae.R1 or cnae.R3
     */
    public static function parse(string $value): string
    {
        return self::digits('cnae.parse', $value);
    }

    /** The record of a code of the table, or null when there is none (C-NULL-1). Never raises for its key. */
    public static function get(string $value): ?CnaeInfo
    {
        $s = self::canonical($value);
        if ($s === null) {
            return null;
        }
        self::$descriptions ??= \array_column(CnaeData::CNAE, 1, 0);

        return isset(self::$descriptions[$s]) ? new CnaeInfo($s, self::$descriptions[$s]) : null;
    }

    /** The seven digits, or null when the value does not have the shape. */
    private static function canonical(string $value): ?string
    {
        $s = Normalise::canonical($value, ' ', self::PATTERN);

        return $s === null ? null : \str_replace(['-', '/'], '', $s);
    }

    /** The seven digits, or invalid_input naming the function and the rule the value breaks. */
    private static function digits(string $fn, string $value): string
    {
        return self::canonical($value)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::brokenRule($value),
            );
    }

    /**
     * The rule a wrong value breaks, in the order of cnae.R6 (DEC-211): an ASCII symbol other than `-` and `/` is
     * cnae.R3, another character but a digit, `-` or `/` is cnae.R1, a `-` or `/` outside the printed form is cnae.R3,
     * and the count is cnae.R1. Over 256 code points or not UTF-8 is cnae.R1 (C-NORM-8).
     */
    private static function brokenRule(string $value): string
    {
        $trimmed = Normalise::bounded($value);
        if ($trimmed === null) {
            return 'cnae.R1';
        }
        $bare = \str_replace(' ', '', $trimmed);
        if (\preg_match('/[!-,.:-@\[-`{-~]/', $bare) === 1) {
            return 'cnae.R3';
        }
        if (\preg_match('~[^0-9/-]~', $bare) === 1) {
            return 'cnae.R1';
        }

        return \preg_match('~[/-]~', $bare) === 1 ? 'cnae.R3' : 'cnae.R1';
    }
}
