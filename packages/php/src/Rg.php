<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Random;
use BrasilInterface\Internal\Uf;

/**
 * State RG, the identity number of each UF (rg.R1 to rg.R10). SP, RJ and MG have a shape and a check digit. Other UFs
 * have a shape only, unless `checkDigit` is false. `generate()` returns test data only: the number may belong to a person.
 */
final class Rg
{
    private const SEPARATORS = '.- ';
    /** The UFs with a check digit (rg.R3, R5, R7). */
    private const CHECKED = ['SP', 'RJ', 'MG'];
    private const MASKS = ['SP' => 'dd.ddd.ddd-d', 'RJ' => 'd.ddd.ddd-d'];
    private const SP_WEIGHTS = [2, 3, 4, 5, 6, 7, 8, 9];
    private const RJ_WEIGHTS = [2, 1, 2, 1, 2, 1, 2];

    /**
     * Whether the value has the shape of the UF and, for SP, RJ and MG, its check digit (rg.R1 to rg.R9).
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes (rg.R1)
     * @throws BrasilInterfaceException unsupported when `checkDigit` is true and the UF has no check digit (rg.R9)
     */
    public static function isValid(string $value, string $uf, bool $checkDigit = true): bool
    {
        $uf = Uf::of('rg.isValid', $uf, 'rg.R1');
        if ($checkDigit && !\in_array($uf, self::CHECKED, true)) {
            throw new BrasilInterfaceException(ErrorKind::Unsupported, 'rg.isValid', "rg.isValid: {$uf} has no check digit rule", rule: 'rg.R9');
        }
        [$pattern] = self::shape($uf);
        $s = Normalise::canonical($value, self::SEPARATORS, $pattern, upper: true);

        return $s !== null && (!$checkDigit || self::checkDigitOk($uf, $s));
    }

    /**
     * The RG with its mask (SP `dd.ddd.ddd-d`, RJ `d.ddd.ddd-d`). MG has no mask, so it comes back canonical.
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes (rg.R1)
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape for its UF (rg.R2, R4, R6, R8)
     */
    public static function format(string $value, string $uf): string
    {
        $uf = Uf::of('rg.format', $uf, 'rg.R1');
        $s = self::canonical('rg.format', $uf, $value);

        return isset(self::MASKS[$uf]) ? Digits::mask(self::MASKS[$uf], $s) : $s;
    }

    /**
     * The canonical RG of the UF: no separators, and MG always with its `M`.
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes (rg.R1)
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape for its UF (rg.R2, R4, R6, R8)
     */
    public static function parse(string $value, string $uf): string
    {
        return self::canonical('rg.parse', Uf::of('rg.parse', $uf, 'rg.R1'), $value);
    }

    /**
     * A random RG of SP, RJ or MG, of the given UF or of one picked at random (rg.R10). Test data only.
     *
     * @param ?string $uf        SP, RJ or MG; null picks one of them at random
     * @param bool    $formatted return the masked form (SP and RJ; MG has no mask)
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes (rg.R1)
     * @throws BrasilInterfaceException unsupported when `uf` is one of the 27 codes but not SP, RJ or MG (rg.R10)
     */
    public static function generate(?string $uf = null, bool $formatted = false): string
    {
        if ($uf === null) {
            $uf = self::CHECKED[Random::int(0, 2)];
        } else {
            $uf = Uf::of('rg.generate', $uf, 'rg.R1');
            if (!\in_array($uf, self::CHECKED, true)) {
                throw new BrasilInterfaceException(ErrorKind::Unsupported, 'rg.generate', "rg.generate: {$uf} has no generator", rule: 'rg.R10');
            }
        }
        $body = Digits::random($uf === 'SP' ? 8 : 7, Digits::DIGITS);
        $s = match ($uf) {
            'SP' => $body . self::spCheckChar($body),
            'RJ' => $body . self::rjDigit($body),
            default => 'M' . $body . self::rjDigit($body),
        };

        return $formatted && isset(self::MASKS[$uf]) ? Digits::mask(self::MASKS[$uf], $s) : $s;
    }

    /** The canonical RG for the UF, or invalid_input naming the UF's shape rule. */
    private static function canonical(string $fn, string $uf, string $value): string
    {
        [$pattern, $rule] = self::shape($uf);
        $s = Normalise::canonical($value, self::SEPARATORS, $pattern, upper: true)
            ?? throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value has the wrong shape", rule: $rule);

        return $uf === 'MG' ? 'M' . \ltrim($s, 'M') : $s;
    }

    /**
     * The shape of a UF after the fold, and the rule of its failure: SP rg.R2, RJ rg.R4, MG rg.R6, other UFs rg.R8.
     *
     * @return array{string, string}
     */
    private static function shape(string $uf): array
    {
        return match ($uf) {
            'SP' => ['/\A[0-9]{8}[0-9X]\z/', 'rg.R2'],
            'RJ' => ['/\A[0-9]{8}\z/', 'rg.R4'],
            'MG' => ['/\AM?[0-9]{8}\z/', 'rg.R6'],
            default => ['/\A[A-Z0-9]+\z/', 'rg.R8'],
        };
    }

    /** The SP check character (rg.R3), or the RJ and MG check digit (rg.R5, rg.R7) on the digits after an M. */
    private static function checkDigitOk(string $uf, string $s): bool
    {
        $digits = \ltrim($s, 'M');
        if ($uf === 'SP') {
            return self::spCheckChar(\substr($digits, 0, 8)) === $s[8];
        }

        return self::rjDigit(\substr($digits, 0, 7)) === Digits::value($digits, 7);
    }

    /** 11 minus the remainder of the weighted sum; 11 gives `0` and 10 gives `X` (rg.R3). */
    private static function spCheckChar(string $body): string
    {
        $check = (11 - Digits::weightedSum($body, self::SP_WEIGHTS) % 11) % 11;

        return $check === 10 ? 'X' : (string) $check;
    }

    /** The check digit of the seven digits (rg.R5): a product of two digits counts as the sum of its digits. */
    private static function rjDigit(string $seven): int
    {
        $sum = 0;
        foreach (self::RJ_WEIGHTS as $i => $weight) {
            $p = Digits::value($seven, $i) * $weight;
            $sum += \intdiv($p, 10) + $p % 10;
        }

        return (10 - $sum % 10) % 10;
    }
}
