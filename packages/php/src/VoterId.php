<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\VoterIdData;
use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Steps;
use BrasilInterface\Internal\Random;

/**
 * Voter registration number, titulo de eleitor (voterId.R1 to voterId.R14). `generate()` returns test data only.
 *
 * Text arguments are `string`: under `strict_types`, a value that is not a string raises `\TypeError` before the function runs (C-NORM-1).
 */
final class VoterId
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A[0-9]{12}\z/';
    private const W1 = [2, 3, 4, 5, 6, 7, 8, 9];
    private const W2 = [7, 8, 9];

    /**
     * Whether the value is a voter ID with its check digits right. `mode` picks the strict or permissive rule (C-MODE-1).
     */
    public static function isValid(string $value, Mode $mode = Mode::Permissive): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::ufOk($s) && self::digitRule($s, $mode) === null;
    }

    /**
     * The twelve digits of a voter ID, without separators.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function parse(string $value): string
    {
        return Normalise::canonicalOrThrow('voterId.parse', $value, self::SEPARATORS, self::PATTERN, 'voterId.R1', steps: new Steps('voterId.R2', 'voterId.R2', 'voterId.R1'));
    }

    /**
     * A random valid voter ID. Test data only.
     */
    public static function generate(): string
    {
        $uf = \str_pad((string) Random::int(1, \count(VoterIdData::UF_CODES)), 2, '0', STR_PAD_LEFT);
        $head = Digits::random(8, Digits::DIGITS) . $uf;
        $dv1 = self::accepted(Digits::weightedSum($head, self::W1), $uf, Mode::Strict)[0];
        $dv2 = self::accepted(Digits::weightedSum(\substr($head, 8) . $dv1, self::W2), $uf, Mode::Strict)[0];

        return $head . $dv1 . $dv2;
    }

    /**
     * The UF of a valid voter ID.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     * @throws BrasilInterfaceException invalid_check_digit when the check digits do not match
     */
    public static function getInfo(string $value): VoterIdInfo
    {
        $s = Normalise::canonicalOrThrow('voterId.getInfo', $value, self::SEPARATORS, self::PATTERN, 'voterId.R1', steps: new Steps('voterId.R2', 'voterId.R2', 'voterId.R1'));
        $uf = VoterIdData::UF_CODES[self::ufCode($s)] ?? null;
        if ($uf === null) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                'voterId.getInfo',
                'voterId.getInfo: UF code outside 01-28',
                rule: 'voterId.R4',
            );
        }
        $rule = self::digitRule($s, Mode::Permissive);
        if ($rule !== null) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidCheckDigit,
                'voterId.getInfo',
                'voterId.getInfo: check digits do not match',
                rule: $rule,
            );
        }

        return new VoterIdInfo($uf);
    }

    /** The UF code at positions 9-10: a key of VoterIdData::UF_CODES when it is 01-28. */
    private static function ufCode(string $s): string
    {
        return \substr($s, 8, 2);
    }

    /** UF code is 01-28 (voterId.R4). */
    private static function ufOk(string $s): bool
    {
        return isset(VoterIdData::UF_CODES[self::ufCode($s)]);
    }

    /**
     * Lowest and highest digit accepted for remainder `sum mod 11` (voterId.R7). Remainder 10 gives 0.
     * Remainder 0 gives 0 or 1 for SP and MG (strict: 1 only). Other remainders give themselves.
     *
     * @return array{int, int}
     */
    private static function accepted(int $sum, string $uf, Mode $mode): array
    {
        $r = $sum % 11;
        if ($r === 10) {
            return [0, 0];
        }
        if ($r === 0 && ($uf === '01' || $uf === '02')) {
            return $mode === Mode::Strict ? [1, 1] : [0, 1];
        }

        return [$r, $r];
    }

    /**
     * The rule of the first check digit that does not match in `mode`: DV1 (position 11) is voterId.R5, DV2 (position 12)
     * voterId.R6, else null. DV2 uses DV1 as written.
     */
    private static function digitRule(string $s, Mode $mode): ?string
    {
        $uf = self::ufCode($s);
        $dv1 = self::accepted(Digits::weightedSum($s, self::W1), $uf, $mode);
        $d1 = Digits::value($s, 10);
        if ($d1 < $dv1[0] || $d1 > $dv1[1]) {
            return 'voterId.R5';
        }
        $dv2 = self::accepted(Digits::weightedSum(\substr($s, 8), self::W2), $uf, $mode);
        $d2 = Digits::value($s, 11);

        return $d2 < $dv2[0] || $d2 > $dv2[1] ? 'voterId.R6' : null;
    }
}
