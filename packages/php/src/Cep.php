<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * CEP, the Correios postal code (cep.R1 to cep.R7). It has no check digit, so `isValid()` checks the shape only.
 * `generate()` returns test data only: the number may be a CEP in use.
 */
final class Cep
{
    private const SEPARATORS = ' .-';
    private const PATTERN = '/\A[0-9]{8}\z/';
    private const MASK = 'ddddd-ddd';
    /** The rule of each failed check (C-ERR-3): a mark is cep.R2, a letter or a digit of another script cep.R3. */
    private const RULES = ['length' => 'cep.R1', 'mark' => 'cep.R2', 'letter' => 'cep.R3', 'shape' => 'cep.R1'];

    /**
     * Whether the value is eight digits once the separators are removed (cep.R1 to cep.R5).
     */
    public static function isValid(string $value): bool
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN) !== null;
    }

    /**
     * The CEP with its mask, `00000-000`.
     *
     * @throws BrasilInterfaceException invalid_input when the value is not eight digits (cep.R1 to cep.R3)
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::canonical('cep.format', $value));
    }

    /** The canonical CEP, or invalid_input naming the rule of the first check the value fails. */
    private static function canonical(string $fn, string $value): string
    {
        return Normalise::canonical($value, self::SEPARATORS, self::PATTERN)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::RULES[Normalise::failedCheck($value, self::SEPARATORS, '0-9', 8)],
            );
    }

    /**
     * A random eight-digit CEP. Test data only.
     *
     * @param bool $formatted return the masked form
     */
    public static function generate(bool $formatted = false): string
    {
        $s = Digits::random(8, Digits::DIGITS);

        return $formatted ? Digits::mask(self::MASK, $s) : $s;
    }
}
