<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\NbsData;
use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * NBS, the national services code: nine digits, the first of them 1, shown `N.NNNN.NN.NN`. `get()` reads the 915 codes
 * of the table; `isValid()` is true when `get()` finds one.
 */
final class Nbs
{
    private const SEPARATORS = '. ';
    private const PATTERN = '/\A1[0-9]{8}\z/';
    private const MASK = 'd.dddd.dd.dd';
    private const RULE = 'nbs.R4';

    /** @var array<array-key, string>|null the title of each code, built on first use */
    private static ?array $titles = null;

    /**
     * Whether the value is one of the 915 codes of the table (nbs.R2).
     */
    public static function isValid(string $value): bool
    {
        return self::get($value) !== null;
    }

    /**
     * The code as `N.NNNN.NN.NN` (nbs.R4).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not nine digits starting with 1 (nbs.R4)
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, Normalise::canonicalOrThrow('nbs.format', $value, self::SEPARATORS, self::PATTERN, self::RULE));
    }

    /**
     * The nine-digit canonical form. The table is not checked (nbs.R4).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not nine digits starting with 1 (nbs.R4)
     */
    public static function parse(string $value): string
    {
        return Normalise::canonicalOrThrow('nbs.parse', $value, self::SEPARATORS, self::PATTERN, self::RULE);
    }

    /** The record of a code of the table, or null when there is none (C-NULL-1). Never raises for its key. */
    public static function get(string $value): ?NbsInfo
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);
        if ($s === null) {
            return null;
        }
        self::$titles ??= \array_column(NbsData::CODES, 1, 0);

        return isset(self::$titles[$s]) ? new NbsInfo($s, self::$titles[$s]) : null;
    }
}
