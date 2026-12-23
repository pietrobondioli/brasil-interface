<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\LegalNatureData;
use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Random;

/**
 * Legal nature codes (natureza jurídica): the 92 codes of the table, shown as NNN-D (legalNature.R1 to R14).
 * `get()` reads the table; `isValid()` is true when `get()` finds one.
 */
final class LegalNature
{
    private const SEPARATORS = '- ';
    private const PATTERN = '/\A[0-9]{4}\z/';
    private const MASK = 'ddd-d';
    /** Every shape failure, a value over the cap or not text included, breaks legalNature.R8 (DEC-223, DEC-225). */
    private const RULE = 'legalNature.R8';

    /** Whether the value is one of the 92 codes of the table (legalNature.R3). */
    public static function isValid(string $value): bool
    {
        return self::get($value) !== null;
    }

    /** The record of a code of the table, or null when there is none (C-NULL-1). Never raises for its key. */
    public static function get(string $value): ?LegalNatureInfo
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);
        if ($s === null) {
            return null;
        }
        foreach (LegalNatureData::LEGAL_NATURE as [$code, $description, $category]) {
            if ($code === $s) {
                return new LegalNatureInfo($code, $description, $category);
            }
        }

        return null;
    }

    /** The name of a code, or null when the value is not one of the 92 codes (C-NULL-1). */
    public static function getDescription(string $value): ?string
    {
        return self::get($value)?->description;
    }

    /**
     * The code as `NNN-D` (legalNature.R12). Checks the shape only, not the table (C-SIG-2).
     *
     * @throws BrasilInterfaceException invalid_input when the value breaks legalNature.R8
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::canonical('legalNature.format', $value));
    }

    /**
     * The four-digit canonical form (legalNature.R13). Checks the shape only, not the table (C-SIG-2).
     *
     * @throws BrasilInterfaceException invalid_input when the value breaks legalNature.R8
     */
    public static function parse(string $value): string
    {
        return self::canonical('legalNature.parse', $value);
    }

    /** A code of the table, for test data only (C-SIG-5): never use it as a real code. */
    public static function generate(): string
    {
        $rows = LegalNatureData::LEGAL_NATURE;

        return $rows[Random::int(0, count($rows) - 1)][0];
    }

    /**
     * The 92 records, in ascending code order (legalNature.R5, R14).
     *
     * @return list<LegalNatureInfo>
     */
    public static function list(): array
    {
        return array_map(
            static fn(array $row): LegalNatureInfo => new LegalNatureInfo($row[0], $row[1], $row[2]),
            LegalNatureData::LEGAL_NATURE,
        );
    }

    /**
     * The records of one category, in ascending code order (legalNature.R10, R14). The category is trimmed (R6).
     *
     * @return list<LegalNatureInfo>
     * @throws BrasilInterfaceException invalid_argument, field category, for anything that is not 1 to 5
     */
    public static function listByCategory(string $category): array
    {
        $digit = Normalise::trimmed($category);
        if (!isset(LegalNatureData::CATEGORIES[$digit])) {
            throw BrasilInterfaceException::badArgument(
                'legalNature.listByCategory',
                'category',
                'legalNature.R10',
                'category must be 1, 2, 3, 4 or 5',
            );
        }

        $out = [];
        foreach (LegalNatureData::LEGAL_NATURE as [$code, $description, $row]) {
            if ($row === $digit) {
                $out[] = new LegalNatureInfo($code, $description, $row);
            }
        }

        return $out;
    }

    /** The canonical code, or invalid_input naming legalNature.R8. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::RULE,
            );
    }
}
