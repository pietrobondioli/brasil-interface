<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\VoterIdData;
use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/** Voter registration number, titulo de eleitor (voterId.R1 to voterId.R14). `generate()` returns test data only. */
final class VoterId
{
    private const SEPARATORS = ' ';
    private const PATTERN = '/\A[0-9]{12}\z/';
    private const W1 = [2, 3, 4, 5, 6, 7, 8, 9];
    private const W2 = [7, 8, 9];

    /** @param Mode|string $mode `permissive` (default) or `strict`; any other string is invalid_argument */
    public static function isValid(mixed $value, Mode|string $mode = Mode::Permissive): bool
    {
        $m = self::mode('voterId.isValid', $mode);
        $s = Normalise::canonical($value, self::SEPARATORS, self::PATTERN);

        return $s !== null && self::ufOk($s) && self::checkDigitsOk($s, $m);
    }

    public static function parse(mixed $value): string
    {
        return Normalise::canonicalOrThrow('voterId.parse', $value, self::SEPARATORS, self::PATTERN);
    }

    /** A strict-mode voter ID with a UF code in 01-28. */
    public static function generate(): string
    {
        $uf = random_int(1, count(VoterIdData::UF_CODES));
        $head = Digits::random(8, Digits::DIGITS) . str_pad((string) $uf, 2, '0', STR_PAD_LEFT);
        $dv1 = self::accepted(Digits::weightedSum($head, self::W1), $uf, Mode::Strict)[0];
        $dv2 = self::accepted(Digits::weightedSum(substr($head, 8) . $dv1, self::W2), $uf, Mode::Strict)[0];

        return $head . $dv1 . $dv2;
    }

    public static function getInfo(mixed $value): VoterIdInfo
    {
        $s = Normalise::canonicalOrThrow('voterId.getInfo', $value, self::SEPARATORS, self::PATTERN);
        $uf = VoterIdData::UF_CODES[sprintf('%02d', self::ufCode($s))] ?? null;
        if ($uf === null) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                'voterId.getInfo',
                'voterId.getInfo: UF code outside 01-28',
            );
        }
        if (!self::checkDigitsOk($s, Mode::Permissive)) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidCheckDigit,
                'voterId.getInfo',
                'voterId.getInfo: check digits do not match',
            );
        }

        return new VoterIdInfo($uf);
    }

    private static function mode(string $fn, Mode|string $mode): Mode
    {
        if ($mode instanceof Mode) {
            return $mode;
        }

        return Mode::tryFrom($mode)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidArgument,
                $fn,
                "{$fn}: mode must be \"permissive\" or \"strict\"",
            );
    }

    /** The UF code at positions 9-10, as a number (00-99). */
    private static function ufCode(string $s): int
    {
        return (int) substr($s, 8, 2);
    }

    /** UF code is 01-28 (voterId.R4). */
    private static function ufOk(string $s): bool
    {
        return isset(VoterIdData::UF_CODES[sprintf('%02d', self::ufCode($s))]);
    }

    /**
     * Digits accepted for remainder `sum mod 11` (voterId.R7). Remainder 10 gives 0. Remainder 0 gives
     * 0 or 1 for SP and MG (strict: 1 only). Other remainders give themselves.
     *
     * @return list<int>
     */
    private static function accepted(int $sum, int $uf, Mode $mode): array
    {
        $r = $sum % 11;
        if ($r === 10) {
            return [0];
        }
        if ($r === 0 && ($uf === 1 || $uf === 2)) {
            return $mode === Mode::Strict ? [1] : [0, 1];
        }

        return [$r];
    }

    /** DV1 (position 11) and DV2 (position 12) match in `mode` (voterId.R5, R6). DV2 uses DV1 as written. */
    private static function checkDigitsOk(string $s, Mode $mode): bool
    {
        $uf = self::ufCode($s);
        $dv1Ok = in_array(Digits::value($s, 10), self::accepted(Digits::weightedSum($s, self::W1), $uf, $mode), true);
        $dv2Ok = in_array(
            Digits::value($s, 11),
            self::accepted(Digits::weightedSum(substr($s, 8), self::W2), $uf, $mode),
            true,
        );

        return $dv1Ok && $dv2Ok;
    }
}
