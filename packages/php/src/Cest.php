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
    /** @var array<string, list<array{string, string, list<string>, string}>>|null */
    private static ?array $rowsByCode = null;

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
        $segments = \array_column(CestData::SEGMENTS, 1, 0);
        $prefix = \substr($s, 0, 2);
        if (!\array_key_exists($prefix, $segments)) {
            return null;
        }
        $rows = self::rowsByCode()[$s] ?? [];
        if ($rows === []) {
            return null;
        }
        $items = array_map(
            static fn(array $r): CestItem => new CestItem($r[0], $r[1], $r[2], $r[3]),
            $rows,
        );

        return new CestInfo($s, $segments[$prefix], $items);
    }

    /**
     * The rows of each code, built once: the table is already in annex and item order (cest_data.py).
     *
     * @return array<string, list<array{string, string, list<string>, string}>>
     */
    private static function rowsByCode(): array
    {
        if (self::$rowsByCode === null) {
            self::$rowsByCode = \array_reduce(
                CestData::CEST,
                static function (array $index, array $row): array {
                    $index[\str_replace('.', '', $row[0])][] = [$row[1], $row[2], $row[3], $row[4]];

                    return $index;
                },
                [],
            );
        }

        return self::$rowsByCode;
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
