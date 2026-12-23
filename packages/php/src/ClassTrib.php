<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\ClassTribData;
use BrasilInterface\Internal\Normalise;

/**
 * cClassTrib, the tax classification of an item under IBS and CBS. `get()` reads the 173 codes of the table;
 * `isValid()` is true when `get()` finds one.
 */
final class ClassTrib
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A[0-9]{6}\z/';

    /** @var array<array-key, ClassTribInfo>|null the record of each code, built on first use */
    private static ?array $rowsByCode = null;

    /**
     * Whether the value is one of the 173 codes of the table (classTrib.R2).
     */
    public static function isValid(string $value): bool
    {
        return self::get($value) !== null;
    }

    /** The record of a code of the table, or null when there is none (C-NULL-1). Never raises for its key. */
    public static function get(string $value): ?ClassTribInfo
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);
        if ($s === null) {
            return null;
        }
        return self::rowsByCode()[$s] ?? null;
    }

    /** @return array<array-key, ClassTribInfo> */
    private static function rowsByCode(): array
    {
        if (self::$rowsByCode === null) {
            self::$rowsByCode = [];
            foreach (ClassTribData::CLASS_TRIB as [$code, $description, $cst, $validFrom, $validUntil]) {
                self::$rowsByCode[$code] = new ClassTribInfo($code, $description, $cst, $validFrom, $validUntil);
            }
        }

        return self::$rowsByCode;
    }
}
