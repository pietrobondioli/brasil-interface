<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\CboData;
use BrasilInterface\Internal\Normalise;

/** An occupation code of the CBO 2002 list, six digits or NNNN-NN (cbo.R1 to cbo.R3). */
final class Cbo
{
    private const HYPHEN_AT = 4; // the printed form NNNN-NN has its hyphen here (cbo.R2, DEC-122)

    /** @var array<array-key, string>|null the title of each code, built on first use */
    private static ?array $titles = null;

    /** Whether the value is one of the 2,694 codes of the CBO 2002 list (cbo.R1 to cbo.R3). Never throws for the value. */
    public static function isValid(string $value): bool
    {
        [$key] = self::check($value);

        return $key !== null && self::find($key) !== null;
    }

    /**
     * `NNNN-NN`. No list check (cbo.R1, R2).
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape
     */
    public static function format(string $value): string
    {
        $s = self::canonical('cbo.format', $value);

        return \substr($s, 0, self::HYPHEN_AT) . '-' . \substr($s, self::HYPHEN_AT);
    }

    /**
     * The six digits, with no hyphen. No list check (cbo.R1, R2).
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape
     */
    public static function parse(string $value): string
    {
        return self::canonical('cbo.parse', $value);
    }

    /** The record of a code in the list, or null when it is absent or malformed (C-NULL-1). */
    public static function get(string $value): ?CboInfo
    {
        [$key] = self::check($value);

        return $key === null ? null : self::find($key);
    }

    /** The six digits, or invalid_input naming the function and the rule the value breaks. */
    private static function canonical(string $fn, string $value): string
    {
        [$key, $rule] = self::check($value);

        return $key ?? throw new BrasilInterfaceException(
            ErrorKind::InvalidInput,
            $fn,
            "{$fn}: value has the wrong shape",
            rule: $rule,
        );
    }

    /**
     * The six digits of the value, or null and the rule it breaks. The cap and the type give cbo.R1 first (C-NORM-8).
     * A symbol is cbo.R2: the hyphen counts only at index 4. Then a letter, a non-ASCII digit or a wrong length is
     * cbo.R1. The ASCII space is a separator anywhere (C-NORM-3).
     *
     * @return array{?string, string}
     */
    private static function check(string $value): array
    {
        $text = Normalise::bounded($value);
        if ($text === null) {
            return [null, 'cbo.R1'];
        }
        $spaced = \str_replace(' ', '', $text);
        foreach (\mb_str_split($spaced, 1, 'UTF-8') as $i => $c) {
            if ($c === '-' ? $i !== self::HYPHEN_AT : \preg_match('/[\p{L}\p{N}]/u', $c) !== 1) {
                return [null, 'cbo.R2'];
            }
        }
        $bare = \str_replace('-', '', $spaced);

        return \preg_match('/\A[0-9]{6}\z/', $bare) === 1 ? [$bare, ''] : [null, 'cbo.R1'];
    }

    /** The record of a code of the list, or null when it is not there. */
    private static function find(string $code): ?CboInfo
    {
        self::$titles ??= \array_column(CboData::CBO, 1, 0);

        return isset(self::$titles[$code]) ? new CboInfo($code, self::$titles[$code]) : null;
    }
}
