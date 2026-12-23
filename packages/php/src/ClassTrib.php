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
        foreach (ClassTribData::CLASS_TRIB as [$code, $description, $cst, $validFrom, $validUntil]) {
            if ($code === $s) {
                return new ClassTribInfo($code, $description, $cst, $validFrom, $validUntil);
            }
        }

        return null;
    }
}
