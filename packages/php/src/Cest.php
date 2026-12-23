<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\CestData;
use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * CEST, the tax substitution code of an item. `get()` reads the items in force of the table; `isValid()` is true when
 * `get()` finds one.
 */
final class Cest
{
    private const SEPARATORS = '. ';
    private const PATTERN = '/\A[0-9]{7}\z/';
    private const MASK = 'dd.ddd.dd';
    /** The rule of each failed check (C-ERR-3): a symbol is cest.R3, a length or a letter cest.R1. */
    private const RULES = ['length' => 'cest.R1', 'mark' => 'cest.R3', 'letter' => 'cest.R1', 'shape' => 'cest.R1'];

    /**
     * Whether the value is an item in force in the table of 22/12/2026 (cest.R5).
     */
    public static function isValid(string $value): bool
    {
        return self::get($value) !== null;
    }

    /**
     * The record of a code, or null when it is not an item in force (cest.R4, R5, C-NULL-1). Never raises for its key.
     */
    public static function get(string $value): ?CestInfo
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);
        if ($s === null) {
            return null;
        }
        $segment = array_column(CestData::SEGMENTS, 1, 0)[substr($s, 0, 2)] ?? null;
        if ($segment === null) {
            return null;
        }
        $found = [];
        foreach (CestData::CEST as [$cest, $annex, $item, $ncm, $description]) {
            if (\str_replace('.', '', $cest) === $s) {
                $key = $annex . '|' . $item;
                $found[$key] ??= ['annex' => $annex, 'item' => $item, 'ncm' => [], 'description' => $description];
                if ($ncm !== null) {
                    $found[$key]['ncm'][] = $ncm;
                }
            }
        }
        if ($found === []) {
            return null;
        }
        $items = array_map(
            static fn(array $i): CestItem => new CestItem($i['annex'], $i['item'], $i['ncm'], $i['description']),
            array_values($found),
        );

        return new CestInfo($s, $segment, $items);
    }

    /**
     * The code as `SS.III.SS` (cest.R7). The segment list is not checked (C-SIG-2).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not seven digits (cest.R1, R3)
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::canonical('cest.format', $value));
    }

    /**
     * The seven-digit canonical form (cest.R8). The segment list is not checked (C-SIG-2).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not seven digits (cest.R1, R3)
     */
    public static function parse(string $value): string
    {
        return self::canonical('cest.parse', $value);
    }

    /** The canonical code, or invalid_input naming the rule of the first check the value fails. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::RULES[Normalise::failedCheck($value, self::SEPARATORS, '0-9', 7)],
            );
    }
}
