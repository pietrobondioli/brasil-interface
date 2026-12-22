<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * The Brazilian passport number: two letters then six digits, with no check digit (passport.R1 to passport.R7).
 * `format()` and `parse()` give the 8-character canonical form. `generate()` is for test data only.
 */
final class Passport
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A[A-Z]{2}[0-9]{6}\z/';
    private const LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';

    /** Whether the value is two letters and six digits (passport.R1, R2, R6). Never throws for the value. */
    public static function isValid(string $value): bool
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN, upper: true) !== null;
    }

    /**
     * The canonical 8-character form, with no spaces and in upper case (passport.R5).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not two letters and six digits (passport.R1, R2)
     */
    public static function format(string $value): string
    {
        return self::canonical('passport.format', $value);
    }

    /**
     * The canonical 8-character form, with no spaces and in upper case (passport.R5).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not two letters and six digits (passport.R1, R2)
     */
    public static function parse(string $value): string
    {
        return self::canonical('passport.parse', $value);
    }

    /** A random number of the right shape, for test data only (passport.R7). It always passes isValid. */
    public static function generate(): string
    {
        return Digits::random(2, self::LETTERS) . Digits::random(6, Digits::DIGITS);
    }

    /** The canonical form, or invalid_input naming the rule of the first check the value fails. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN, upper: true)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::failedRule($value),
            );
    }

    /** passport.R2 when the value is eight characters and a letter place holds a non-letter, else passport.R1. */
    private static function failedRule(string $value): string
    {
        $bare = \str_replace(self::SEPARATORS, '', Normalise::bounded($value) ?? '');
        $wrongLetter = \mb_strlen($bare, 'UTF-8') === 8 && \preg_match('/\A[A-Za-z]{2}/', $bare) !== 1;

        return $wrongLetter ? 'passport.R2' : 'passport.R1';
    }
}
