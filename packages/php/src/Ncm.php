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
    private const CODE_LENGTH = 8;
    private const PRINTED_DOTS = [4, 7];

    /** @var array<string, true>|null the items keyed by NNNN.NN.NN, built on first use */
    private static ?array $items = null;

    /**
     * Whether the value is one of the 10,516 items of the table, after the shape rules (ncm.R2, R3).
     */
    public static function isValid(string $value): bool
    {
        if (self::dotOutOfPlace($value)) {
            return false;
        }
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);
        if ($s === null) {
            return false;
        }
        self::$items ??= \array_fill_keys(\array_column(NcmData::NCM, 0), true);

        return isset(self::$items[Digits::mask(self::MASK, $s)]);
    }

    /**
     * The item as `NNNN.NN.NN` (ncm.R3).
     *
     * @throws BrasilInterfaceException invalid_input when a dot is out of place (ncm.R3) or the value is not eight digits (ncm.R1)
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::canonical('ncm.format', $value));
    }

    /**
     * The eight-digit canonical form. The table is not checked (ncm.R3).
     *
     * @throws BrasilInterfaceException invalid_input when a dot is out of place (ncm.R3) or the value is not eight digits (ncm.R1)
     */
    public static function parse(string $value): string
    {
        return self::canonical('ncm.parse', $value);
    }

    /** The canonical item, or invalid_input under ncm.R3 when a dot is out of place, else under ncm.R1. */
    private static function canonical(string $fn, string $value): string
    {
        if (self::dotOutOfPlace($value)) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: a dot is not in NNNN.NN.NN",
                rule: 'ncm.R3',
            );
        }

        return Normalise::canonicalOrThrow($fn, $value, self::SEPARATORS, self::PATTERN, 'ncm.R1');
    }

    /**
     * A dot counts only in the printed form NNNN.NN.NN, and only on a complete code: 8 characters once the spaces
     * and dots are removed (DEC-244). Never throws.
     */
    private static function dotOutOfPlace(string $value): bool
    {
        $text = Normalise::bounded($value);
        if ($text === null) {
            return false;
        }
        $chars = \mb_str_split(\str_replace(' ', '', $text), 1, 'UTF-8');
        $dots = \array_keys($chars, '.', true);

        return \count($chars) - \count($dots) === self::CODE_LENGTH
            && $dots !== []
            && $dots !== self::PRINTED_DOTS;
    }
}
