<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * CEST, the tax substitution code of an item. Only `format()` and `parse()`: the segment list and the items in force
 * are not built yet, so there is no `isValid()` and no `get()`.
 */
final class Cest
{
    private const SEPARATORS = '. ';
    private const PATTERN = '/\A[0-9]{7}\z/';
    private const MASK = 'dd.ddd.dd';
    /** The rule of each failed check (C-ERR-3): a symbol is cest.R3, a length or a letter cest.R1. */
    private const RULES = ['length' => 'cest.R1', 'mark' => 'cest.R3', 'letter' => 'cest.R1', 'shape' => 'cest.R1'];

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
