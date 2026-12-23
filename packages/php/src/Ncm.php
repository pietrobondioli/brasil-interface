<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\NcmData;
use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * NCM, the item of the Mercosur goods nomenclature. `isValid()` is membership in the 10,516 items of the Siscomex
 * file; `format()` and `parse()` check the shape only.
 */
final class Ncm
{
    private const SEPARATORS = '. ';
    private const PATTERN = '/\A[0-9]{8}\z/';
    private const MASK = 'dddd.dd.dd';

    /**
     * Whether the value is one of the 10,516 items of the table, after the shape rule (ncm.R2).
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);
        if ($s === null) {
            return false;
        }

        return \in_array(Digits::mask(self::MASK, $s), \array_column(NcmData::NCM, 0), true);
    }

    /**
     * The item as `NNNN.NN.NN` (ncm.R3).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not eight digits (ncm.R1)
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::canonical('ncm.format', $value));
    }

    /**
     * The eight-digit canonical form. The table is not checked (ncm.R3).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not eight digits (ncm.R1)
     */
    public static function parse(string $value): string
    {
        return self::canonical('ncm.parse', $value);
    }

    /** The canonical item, or invalid_input naming ncm.R1. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: 'ncm.R1',
            );
    }
}
