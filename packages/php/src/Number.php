<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Normalise;

/** Whole numbers in words: `1205` is `mil duzentos e cinco` (number.R1 to R11). */
final class Number
{
    private const MAX_CODE_POINTS = 256; // C-NORM-8
    private const MAX_DIGITS = 12; // number.R10: below 10^12
    private const UNITS = [
        '', 'um', 'dois', 'três', 'quatro', 'cinco', 'seis', 'sete', 'oito', 'nove', 'dez', 'onze', 'doze',
        'treze', '', 'quinze', 'dezesseis', 'dezessete', 'dezoito', 'dezenove',
    ];
    private const TENS = ['', '', 'vinte', 'trinta', 'quarenta', 'cinquenta', 'sessenta', 'setenta', 'oitenta', 'noventa'];
    private const HUNDREDS = [
        '', 'cento', 'duzentos', 'trezentos', 'quatrocentos', 'quinhentos', 'seiscentos', 'setecentos',
        'oitocentos', 'novecentos',
    ];
    private const HUNDREDS_FEMININE = [
        '', 'cento', 'duzentas', 'trezentas', 'quatrocentas', 'quinhentas', 'seiscentas', 'setecentas',
        'oitocentas', 'novecentas',
    ];
    /** The classes, largest first: a power of ten, the word for one and the scale word of any other count (number.R4, R7). */
    private const CLASSES = [
        [1000000000, 'um bilhão', ' bilhões'],
        [1000000, 'um milhão', ' milhões'],
        [1000, 'mil', ' mil'],
        [1, '', ''],
    ];

    /**
     * The whole number in Portuguese words, in lower case. `gender` gives the feminine forms (number.R8) and `fourteen`
     * the spelling of 14 (number.R9).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not digits (number.R1, R2)
     * @throws BrasilInterfaceException out_of_range when the value is ten to the twelfth or more (number.R10)
     */
    public static function convertToWords(string $value, Gender $gender = Gender::Masculine, Fourteen $fourteen = Fourteen::Quatorze): string
    {
        $digits = \ltrim(self::digitsOf($value), '0');
        $digits = $digits === '' ? '0' : $digits;
        if (\strlen($digits) > self::MAX_DIGITS) {
            throw new BrasilInterfaceException(ErrorKind::OutOfRange, 'number.convertToWords', 'number.convertToWords: value is ten to the twelfth or more', rule: 'number.R10');
        }
        if ($digits === '0') {
            return 'zero';
        }

        return self::wordsOf(\str_pad($digits, self::MAX_DIGITS, '0', \STR_PAD_LEFT), $gender, $fourteen->value);
    }

    /** The trimmed digits, or invalid_input: number.R2 for a value over the cap, number.R1 for any other wrong value. */
    private static function digitsOf(string $value): string
    {
        $fn = 'number.convertToWords';
        $digits = Normalise::bounded($value);
        if ($digits === null) {
            $rule = \preg_match('//u', $value) === 1 && \mb_strlen($value, 'UTF-8') > self::MAX_CODE_POINTS ? 'number.R2' : 'number.R1';
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value is not digits", rule: $rule);
        }
        if (\preg_match('/\A[0-9]+\z/', $digits) !== 1) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value is not digits", rule: 'number.R1');
        }

        return $digits;
    }

    /** The words of the 12 digits `$digits`, from the largest class down, with the joins of number.R6. Each class is three digits, so no int holds the whole number (32-bit PHP). */
    private static function wordsOf(string $digits, Gender $gender, string $fourteen): string
    {
        $groups = [];
        foreach (self::CLASSES as $k => [, $one, $plural]) {
            $value = (int) \substr($digits, 3 * $k, 3);
            if ($value > 0) {
                $scale = $k >= 2 ? $gender : Gender::Masculine;
                $text = $value === 1 && $one !== '' ? $one : self::classWords($value, $scale, $fourteen) . $plural;
                $groups[] = [$value, $text];
            }
        }
        $words = '';
        foreach ($groups as $k => [$value, $text]) {
            if ($k > 0) {
                $words .= $k === \count($groups) - 1 && ($value < 100 || $value % 100 === 0) ? ' e ' : ' ';
            }
            $words .= $text;
        }

        return $words;
    }

    /** A class of value 1 to 999 in words (number.R5). */
    private static function classWords(int $value, Gender $gender, string $fourteen): string
    {
        if ($value === 100) {
            return 'cem';
        }
        $words = [];
        $hundreds = \intdiv($value, 100);
        $rest = $value % 100;
        if ($hundreds > 0) {
            $words[] = $gender === Gender::Feminine ? self::HUNDREDS_FEMININE[$hundreds] : self::HUNDREDS[$hundreds];
        }
        if ($rest >= 20) {
            $words[] = self::TENS[\intdiv($rest, 10)];
            if ($rest % 10 > 0) {
                $words[] = self::unitWord($rest % 10, $gender, $fourteen);
            }
        } elseif ($rest > 0) {
            $words[] = self::unitWord($rest, $gender, $fourteen);
        }

        return \implode(' e ', $words);
    }

    /** One word for 1 to 19, `fourteen` being the word for 14 (number.R5, R8, R9). */
    private static function unitWord(int $n, Gender $gender, string $fourteen): string
    {
        if ($n === 14) {
            return $fourteen;
        }
        if ($gender === Gender::Feminine && $n <= 2) {
            return $n === 1 ? 'uma' : 'duas';
        }

        return self::UNITS[$n];
    }
}
