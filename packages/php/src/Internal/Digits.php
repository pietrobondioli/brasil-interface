<?php

declare(strict_types=1);

namespace BrasilInterface\Internal;

/** Check-digit arithmetic and mask writing, shared by every domain. */
final class Digits
{
    public const DIGITS = '0123456789';
    public const ALNUM_UPPER = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';

    /** Character value: code minus 48, so 0-9 give 0-9 and A-Z give 17-42 (CNPJ R4). */
    public static function value(string $s, int $i): int
    {
        return \ord($s[$i]) - 48;
    }

    /**
     * Sum of character values times weights, left to right. Uses as many characters as there are
     * weights, so callers pass the whole value or a slice that starts at the first weighted position.
     *
     * @param list<int> $weights
     */
    public static function weightedSum(string $chars, array $weights): int
    {
        $sum = 0;
        foreach ($weights as $i => $weight) {
            $sum += self::value($chars, $i) * $weight;
        }

        return $sum;
    }

    /** Mod-11 check digit (CPF R3, CNPJ R5, PIS R4): 0 for remainder 0 or 1, else 11 minus it. */
    public static function mod11(int $sum): int
    {
        $r = $sum % 11;

        return $r < 2 ? 0 : 11 - $r;
    }

    /**
     * Weights 2 to 9 cycling from the right, as NF-e and NFS-e keys use (R5, R8): the last character gets 2.
     *
     * @return list<int>
     */
    public static function weightsFromRight(int $n): array
    {
        $weights = [];
        for ($i = 0; $i < $n; $i++) {
            $weights[] = ($n - 1 - $i) % 8 + 2;
        }

        return $weights;
    }

    /** The check digit of a key body (NF-e R5, NFS-e R8): mod 11 of the weighted sum, the last character weighing 2. */
    public static function keyCheckDigit(string $body): int
    {
        return self::mod11(self::weightedSum($body, self::weightsFromRight(\strlen($body))));
    }

    public static function allSame(string $s): bool
    {
        return \count(\array_unique(\str_split($s))) === 1;
    }

    /** $n characters drawn uniformly from $alphabet, with random_int. */
    public static function random(int $n, string $alphabet): string
    {
        $out = '';
        for ($i = 0; $i < $n; $i++) {
            $out .= $alphabet[Random::int(0, \strlen($alphabet) - 1)];
        }

        return $out;
    }

    /** Each `d` in the pattern takes the next character of $chars; other pattern characters stay. */
    public static function mask(string $pattern, string $chars): string
    {
        $out = '';
        $next = 0;
        foreach (\str_split($pattern) as $c) {
            if ($c === 'd') {
                $out .= $chars[$next];
                $next++;
            } else {
                $out .= $c;
            }
        }

        return $out;
    }
}
