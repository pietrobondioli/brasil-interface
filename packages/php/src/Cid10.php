<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\Cid10Data;
use BrasilInterface\Internal\Normalise;

/** A CID-10 code of the list, 3 or 4 characters (cid10.R1 to cid10.R6). */
final class Cid10
{
    private const SEPARATORS = '. ';
    private const PATTERN = '/\A[A-Z][0-9]{2}[0-9]?\z/';
    private const FULL_LENGTH = 4; // a subcategory, with its subdivision digit

    /** @var array<string, Cid10Info>|null the record of each code, built on first use */
    private static ?array $rowsByCode = null;

    /** Whether the value is a code of the CID-10 list (cid10.R1 to cid10.R3). Never throws for the value. */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN, true);

        return $s !== null && self::find($s) !== null;
    }

    /**
     * `AAA.D` for four characters and `AAA` for three. No list check (cid10.R1, R2).
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape
     */
    public static function format(string $value): string
    {
        $s = self::canonical('cid10.format', $value);

        return \strlen($s) === self::FULL_LENGTH ? \substr($s, 0, 3) . '.' . \substr($s, 3) : $s;
    }

    /**
     * The canonical form, `AAA` or `AAAD`, with no dot. No list check.
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape
     */
    public static function parse(string $value): string
    {
        return self::canonical('cid10.parse', $value);
    }

    /** The record of a code in the list, or null when it is absent or malformed (C-NULL-1). */
    public static function get(string $value): ?Cid10Info
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN, true);

        return $s === null ? null : self::find($s);
    }

    /** The canonical code, or invalid_input naming the rule of the first check the value fails. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN, true)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::failedRule($value),
            );
    }

    /** cid10.R2 for a character that is neither a letter nor a number, else cid10.R1 (alphabet or length). */
    private static function failedRule(string $value): string
    {
        $bare = \strtoupper(\str_replace(\str_split(self::SEPARATORS), '', Normalise::bounded($value) ?? ''));

        return \preg_match('/[^\p{L}\p{N}]/u', $bare) === 1 ? 'cid10.R2' : 'cid10.R1';
    }

    /** The record of a code of the list, or null when it is not there. */
    private static function find(string $code): ?Cid10Info
    {
        return self::rowsByCode()[$code] ?? null;
    }

    /** @return array<string, Cid10Info> */
    private static function rowsByCode(): array
    {
        if (self::$rowsByCode === null) {
            self::$rowsByCode = [];
            foreach (Cid10Data::CID10 as [$code, $description, $classif, $restrSexo, $causaObito]) {
                self::$rowsByCode[$code] = new Cid10Info($code, $description, $classif, $restrSexo, $causaObito);
            }
        }

        return self::$rowsByCode;
    }
}
