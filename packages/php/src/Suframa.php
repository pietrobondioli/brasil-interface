<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Random;

/**
 * SUFRAMA registration: 8 or 9 digits, the 9th a check digit (suframa.R1 to R5). `generate()` returns test data only.
 */
final class Suframa
{
    private const SEPARATORS = '';
    private const PATTERN = '/\A[0-9]{8,9}\z/';
    private const WEIGHTS = [9, 8, 7, 6, 5, 4, 3, 2];
    /** The rule of each failed check (C-ERR-3): a symbol is suframa.R2, a letter, a non-ASCII digit or a length suframa.R1. */
    private const RULES = ['length' => 'suframa.R1', 'mark' => 'suframa.R2', 'letter' => 'suframa.R1', 'shape' => 'suframa.R1'];

    /**
     * Whether the value is a SUFRAMA registration: 8 or 9 digits, no `00` prefix (suframa.R4) and the check digit right
     * (suframa.R5). Never throws for a bad value.
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::valid(self::nine($s));
    }

    /**
     * The 9-digit canonical form (suframa.R3). Checks the shape and the 00 prefix (suframa.R4), not the check digit.
     *
     * @throws BrasilInterfaceException invalid_input when the value is not 8 or 9 digits (suframa.R1, suframa.R2)
     */
    public static function format(string $value): string
    {
        return self::shaped('suframa.format', $value);
    }

    /**
     * The same result as `format()`: the sources give no mask.
     *
     * @throws BrasilInterfaceException invalid_input when the value is not 8 or 9 digits (suframa.R1, suframa.R2)
     */
    public static function parse(string $value): string
    {
        return self::shaped('suframa.parse', $value);
    }

    /** A value that passes `isValid()`. Test data only. */
    public static function generate(): string
    {
        $body = \sprintf('%02d', Random::int(1, 99)) . Digits::random(6, Digits::DIGITS);

        return $body . self::checkDigit($body);
    }

    /** The 9-digit form; a 00 prefix is invalid_input naming suframa.R4 (C-SIG-2). */
    private static function shaped(string $fn, string $value): string
    {
        $n = self::nine(self::canonical($fn, $value));
        if (\str_starts_with($n, '00')) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value starts with 00", rule: 'suframa.R4');
        }

        return $n;
    }

    /** The canonical 8 or 9 digits, or invalid_input naming the rule of the first check the value fails. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::RULES[Normalise::failedCheck($value, self::SEPARATORS, '0-9', 9)],
            );
    }

    /** An 8-digit value gets one `0` on the left (suframa.R3). */
    private static function nine(string $digits): string
    {
        return \strlen($digits) === 8 ? '0' . $digits : $digits;
    }

    /** The 9th digit is the check digit of the first 8, and the value has no `00` prefix (suframa.R4, R5). */
    private static function valid(string $v): bool
    {
        return !\str_starts_with($v, '00') && Digits::value($v, 8) === self::checkDigit(\substr($v, 0, 8));
    }

    /** The check digit of the first 8 digits (suframa.R5). */
    private static function checkDigit(string $body): int
    {
        return Digits::mod11(Digits::weightedSum($body, self::WEIGHTS));
    }
}
