<?php

declare(strict_types=1);

namespace BrasilInterface\Internal;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;

/** Input normalisation (conventions C-NORM-2 to C-NORM-8), shared by every domain. */
final class Normalise
{
    private const MAX_CODE_POINTS = 256; // C-NORM-8

    // Unicode White_Space (C-NORM-2), listed on purpose: PHP trim() keeps U+00A0 and strips NUL.
    private const WHITE_SPACE = '\x{9}-\x{d}\x{20}\x{85}\x{a0}\x{1680}\x{2000}-\x{200a}\x{2028}\x{2029}\x{202f}\x{205f}\x{3000}';
    private const TRIM = '/\A[' . self::WHITE_SPACE . ']+|[' . self::WHITE_SPACE . ']+\z/u';
    private const SPACES = '/[' . self::WHITE_SPACE . ']+/u';

    /** The C-NORM-2 trim of a string of valid UTF-8. Callers with any value use `trimmed`. */
    public static function trim(string $value): string
    {
        return self::pcre(\preg_replace(self::TRIM, '', $value));
    }

    /** The C-NORM-2 trim of a string, or '' when it is not valid UTF-8 (C-NORM-1): PCRE with /u refuses it. */
    public static function trimmed(string $value): string
    {
        return \preg_match('//u', $value) === 1 ? self::trim($value) : '';
    }

    /** A PCRE result, or a LogicException when PCRE failed (a limit is not bad input). */
    private static function pcre(?string $out): string
    {
        return $out ?? throw new \LogicException('normalise: PCRE failed (limit reached)');
    }

    /** The trimmed value with each run of white space as one space (C-NORM-10 names). */
    public static function collapse(string $value): string
    {
        return self::pcre(\preg_replace(self::SPACES, ' ', self::trim($value)));
    }

    /**
     * The trimmed value, or null when it is not a UTF-8 string or is longer than 256 code points
     * (C-NORM-1, C-NORM-8). The length is counted before the trim.
     */
    public static function bounded(string $value): ?string
    {
        if (\preg_match('//u', $value) !== 1) {
            return null;
        }
        if (\mb_strlen($value, 'UTF-8') > self::MAX_CODE_POINTS) {
            return null;
        }

        return self::trim($value);
    }

    /**
     * The canonical form, or null when the value is not a UTF-8 string, is longer than 256 code points,
     * or does not match the shape after the steps above. Throws LogicException only when PCRE itself fails
     * (a limit), so that a failure is never read as a wrong answer.
     *
     * @param string $separators characters removed anywhere (C-NORM-3)
     * @param string $pattern    the canonical shape, checked after folding (C-NORM-4, C-NORM-5)
     * @param bool   $upper      fold ASCII a-z to upper case first (C-NORM-5)
     */
    public static function canonical(string $value, string $separators, string $pattern, bool $upper = false): ?string
    {
        $trimmed = self::bounded($value);
        if ($trimmed === null) {
            return null;
        }
        $bare = \str_replace(\str_split($separators), '', $trimmed);
        if ($upper) {
            $bare = \strtoupper($bare); // ASCII only since PHP 8.2
        }

        return \preg_match($pattern, $bare) === 1 ? $bare : null;
    }

    /**
     * The rule a value that did not normalise breaks first (as the Python `_broken_rule`): the length rule when it is not
     * text or is over the cap; the symbol rule for a character that is not an ASCII letter, digit or separator; the
     * alphabet rule for an ASCII letter or digit outside `$steps->chars`; the length rule for the wrong count; else `$rule`.
     * Only call it when `canonical` returned null.
     */
    public static function brokenRule(string $value, string $separators, Steps $steps, string $rule, bool $upper = false): string
    {
        $trimmed = self::bounded($value);
        if ($trimmed === null) {
            return $steps->length;
        }
        $bare = \str_replace(\str_split($separators), '', $trimmed);
        if ($upper) {
            $bare = \strtoupper($bare);
        }
        if (\preg_match('/[^0-9A-Za-z]/', $bare) === 1) {
            return $steps->symbol;
        }
        if (\preg_match("/[^{$steps->chars}]/", $bare) === 1) {
            return $steps->alphabet;
        }

        return \strlen($bare) === $steps->size ? $rule : $steps->length;
    }

    /**
     * `canonical`, or invalid_input naming the function and the rule of the first step the value breaks: `$steps` when
     * the domain has them (see `brokenRule`), else its shape rule `$rule`, e.g. `cpf.R1`.
     */
    public static function canonicalOrThrow(
        string $fn,
        string $value,
        string $separators,
        string $pattern,
        string $rule,
        bool $upper = false,
        ?Steps $steps = null,
    ): string {
        return self::canonical($value, $separators, $pattern, $upper)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: $steps === null ? $rule : self::brokenRule($value, $separators, $steps, $rule, $upper),
            );
    }

    /** The accented letters that fold, by base letter (C-NORM-10). */
    private const ACCENTS = [
        'a' => 'áàâãäÁÀÂÃÄ',
        'c' => 'çÇ',
        'e' => 'éêÉÊ',
        'i' => 'íÍ',
        'o' => 'óôõÓÔÕ',
        'u' => 'úüÚÜ',
    ];

    /**
     * Each accented letter, as the base letter it folds to. Build it once and pass it to `foldName`.
     *
     * @return array<string, string>
     */
    public static function accents(): array
    {
        $map = [];
        foreach (self::ACCENTS as $base => $letters) {
            foreach (\mb_str_split($letters) as $letter) {
                $map[$letter] = $base;
            }
        }

        return $map;
    }

    /**
     * The form two names compare in: one space between words, no accents, ASCII lower case (C-NORM-10, DEC-45).
     *
     * @param array<string, string> $accents from `accents()`
     */
    public static function foldName(string $name, array $accents): string
    {
        return \strtr(\strtolower(self::collapse($name)), $accents);
    }
}
