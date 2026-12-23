<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\CepData;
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
     * The canonical CEP: eight digits, no mask (cep.R16).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not eight digits (cep.R1 to cep.R3)
     */
    public static function parse(string $value): string
    {
        return self::canonical('cep.parse', $value);
    }

    /**
     * The UF that owns the CEP's range (cep.R19).
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape (cep.R1 to cep.R3), out_of_range for 00000000 to 00999999 (cep.R21), and unsupported for a range with no UF (cep.R20)
     */
    public static function getState(string $value): CepState
    {
        $s = self::canonical('cep.getState', $value);
        if (\strcmp($s, '01000000') < 0) {
            throw new BrasilInterfaceException(
                ErrorKind::OutOfRange,
                'cep.getState',
                'cep.getState: 00000000 to 00999999 is out of range',
                rule: 'cep.R21',
            );
        }
        // The table covers 01000000 to 99999999 with no gap (cep.R22), so one row always matches.
        $uf = \array_reduce(
            CepData::CEP_RANGES,
            static fn(string $owner, array $row): string => \strcmp($row[0], $s) <= 0 && \strcmp($s, $row[1]) <= 0 ? $row[2] : $owner,
            '',
        );
        if ($uf === '') {
            throw new BrasilInterfaceException(
                ErrorKind::Unsupported,
                'cep.getState',
                'cep.getState: no UF for this CEP range',
                rule: 'cep.R20',
            );
        }

        return new CepState($uf);
    }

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
