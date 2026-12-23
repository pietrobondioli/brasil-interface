<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\CfopData;
use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * CFOP, the fiscal operation code of an NF-e item. `get()` reads the 619 codes of the table; `isValid()` is true when
 * `get()` finds one.
 */
final class Cfop
{
    private const SEPARATORS = '. ';
    private const PATTERN = '/\A[0-9]{4}\z/';
    private const MASK = 'd.ddd';
    /** The rule of each failed check (C-ERR-3): a symbol is cfop.R2, a length or a letter cfop.R1. */
    private const RULES = ['length' => 'cfop.R1', 'mark' => 'cfop.R2', 'letter' => 'cfop.R1', 'shape' => 'cfop.R1'];

    /** @var array<string, CfopInfo>|null the record of each code without its dot, built on first use */
    private static ?array $rowsByCode = null;

    /**
     * Whether the value is one of the 619 codes of the table (cfop.R3).
     */
    public static function isValid(string $value): bool
    {
        return self::get($value) !== null;
    }

    /**
     * The code as `X.XXX` (cfop.R6).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not four digits (cfop.R1, R2)
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::canonical('cfop.format', $value));
    }

    /**
     * The four-digit canonical form. The table is not checked (cfop.R7).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not four digits (cfop.R1, R2)
     */
    public static function parse(string $value): string
    {
        return self::canonical('cfop.parse', $value);
    }

    /** The record of a code of the table, or null when there is none (C-NULL-1). Never raises for its key. */
    public static function get(string $value): ?CfopInfo
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);
        if ($s === null) {
            return null;
        }
        return self::rowsByCode()[$s] ?? null;
    }

    /** @return array<string, CfopInfo> */
    private static function rowsByCode(): array
    {
        if (self::$rowsByCode === null) {
            self::$rowsByCode = [];
            foreach (CfopData::CFOP as [$code, $description, $direction, $destination]) {
                self::$rowsByCode[\str_replace('.', '', $code)] = new CfopInfo($code, $description, $direction, $destination);
            }
        }

        return self::$rowsByCode;
    }

    /** The canonical code, or invalid_input naming the rule of the first check the value fails. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::RULES[Normalise::failedCheck($value, self::SEPARATORS, '0-9', 4)],
            );
    }
}
