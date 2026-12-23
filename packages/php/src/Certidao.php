<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Normalise;

/**
 * Codigo Nacional de Matricula (CNM), 16 digits shown `CCCCCC.L.NNNNNNN-DD` (certidao.R1 to R4). There is no isValid:
 * it is on hold (DEC-2).
 */
final class Certidao
{
    private const SEPARATORS = '';
    private const PATTERN = '/\A[0-9]{16}\z/';
    private const MASK = 'dddddd.d.ddddddd-dd';
    /** The rule of each failed check (C-ERR-3): a symbol is certidao.R2, a letter, a non-ASCII digit or a length certidao.R1. */
    private const RULES = ['length' => 'certidao.R1', 'mark' => 'certidao.R2', 'letter' => 'certidao.R1', 'shape' => 'certidao.R1'];

    /**
     * Formats as `CCCCCC.L.NNNNNNN-DD`. Checks the shape and the book only, not the check digits.
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape (certidao.R1, R2) or book (certidao.R3)
     */
    public static function format(string $value): string
    {
        return Digits::mask(self::MASK, self::canonical('certidao.format', $value));
    }

    /**
     * The 16 digits without the mask. Checks the shape and the book only, not the check digits.
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape (certidao.R1, R2) or book (certidao.R3)
     */
    public static function parse(string $value): string
    {
        return self::canonical('certidao.parse', $value);
    }

    /**
     * The four fields of a valid CNM.
     *
     * @throws BrasilInterfaceException invalid_input for a wrong shape or book, invalid_check_digit when DD is wrong (certidao.R4)
     */
    public static function getInfo(string $value): CertidaoInfo
    {
        $s = self::canonical('certidao.getInfo', $value);
        if (self::checkDigits(\substr($s, 0, 14)) !== \substr($s, 14)) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidCheckDigit,
                'certidao.getInfo',
                'certidao.getInfo: wrong check digits',
                rule: 'certidao.R4',
            );
        }

        return new CertidaoInfo(\substr($s, 0, 6), $s[6], \substr($s, 7, 7), \substr($s, 14));
    }

    /** The 16 digits, with the book (certidao.R3) checked. */
    private static function canonical(string $fn, string $value): string
    {
        $text = self::unmask($value);
        $s = Normalise::canonical($text, self::SEPARATORS, self::PATTERN)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                $fn,
                "{$fn}: value has the wrong shape",
                rule: self::RULES[Normalise::failedCheck($text, self::SEPARATORS, '0-9', 16)],
            );
        if ($s[6] !== '2' && $s[6] !== '3') {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: the book is not 2 or 3", rule: 'certidao.R3');
        }

        return $s;
    }

    /**
     * The value without its three separators when it is exactly the masked form (DEC-292). Otherwise the value itself,
     * so a separator in any other place still fails.
     */
    private static function unmask(string $value): string
    {
        $text = Normalise::bounded($value);
        if ($text === null) {
            return $value;
        }
        $chars = \mb_str_split($text, 1, 'UTF-8');
        if (\count($chars) !== \strlen(self::MASK)) {
            return $value;
        }
        $out = '';
        foreach ($chars as $i => $c) {
            if (self::MASK[$i] === 'd') {
                $out .= $c;
            } elseif ($c !== self::MASK[$i]) {
                return $value;
            }
        }

        return $out;
    }

    /** The check digits DD of the 14-digit number N: 98 - ((N * 100) mod 97), as two digits (R4). */
    private static function checkDigits(string $n14): string
    {
        $r = 0;
        foreach (\str_split($n14) as $c) {
            $r = ($r * 10 + \ord($c) - 48) % 97;
        }

        return \sprintf('%02d', 98 - ($r * 3) % 97);
    }
}
