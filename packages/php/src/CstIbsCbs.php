<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\CstIbsCbsData;
use BrasilInterface\Internal\Normalise;

/**
 * CST IBS/CBS, the tax situation of an operation under IBS and CBS. `get()` reads the 18 codes of the table;
 * `isValid()` is true when `get()` finds one.
 */
final class CstIbsCbs
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A[0-9]{3}\z/';

    /**
     * Whether the value is one of the 18 codes of the table (cstIbsCbs.R2).
     */
    public static function isValid(string $value): bool
    {
        return self::get($value) !== null;
    }

    /** The record of a code of the table, or null when there is none (C-NULL-1). Never raises for its key. */
    public static function get(string $value): ?CstIbsCbsInfo
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);
        if ($s === null) {
            return null;
        }
        foreach (CstIbsCbsData::CST_IBS_CBS as [$code, $description, $validFrom, $validUntil]) {
            if ($code === $s) {
                return new CstIbsCbsInfo($code, $description, $validFrom, $validUntil);
            }
        }

        return null;
    }
}
