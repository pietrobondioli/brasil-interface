<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Normalise;

/**
 * Money amounts as text: `R$ 1.234,50` and the amount in words (currency.R1 to currency.R19). Amounts are exact, no floats.
 *
 * Text arguments are `string`: under `strict_types`, a value that is not a string raises `\TypeError` before the function runs (C-NORM-1).
 */
final class Currency
{
    private const AMOUNT = '/\A0*(?<whole>[0-9]+)(?:\.(?<cents>[0-9]{1,2}))?\z/';
    private const MAX_DIGITS = 12; // R16: below one trillion
    private const DISPLAY = '/\A(?:R\$ )?(?<whole>[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+),(?<cents>[0-9]{2})\z/';
    private const GROUPED = '/\A(?:R\$ )?[0-9.]+,[0-9]{2}\z/';
    private const UNITS = [
        '', 'um', 'dois', 'três', 'quatro', 'cinco', 'seis', 'sete', 'oito', 'nove', 'dez', 'onze', 'doze',
        'treze', 'quatorze', 'quinze', 'dezesseis', 'dezessete', 'dezoito', 'dezenove',
    ];
    private const TENS = ['', '', 'vinte', 'trinta', 'quarenta', 'cinquenta', 'sessenta', 'setenta', 'oitenta', 'noventa'];
    private const HUNDREDS = [
        '', 'cento', 'duzentos', 'trezentos', 'quatrocentos', 'quinhentos', 'seiscentos', 'setecentos',
        'oitocentos', 'novecentos',
    ];
    /** One of each class of three digits, billions first, and what follows the words of any other count. */
    private const CLASSES = [
        ['um bilhão', ' bilhões'],
        ['um milhão', ' milhões'],
        ['mil', ' mil'],
        ['um', ''],
    ];

    /**
     * The amount as `R$ 1.234,50`. `value` is an amount like `1234.5`.
     *
     * @throws BrasilInterfaceException invalid_input when the value is not an amount like 1234.5
     */
    public static function format(string $value): string
    {
        [$whole, $cents] = self::amountOf('currency.format', $value);

        return 'R$ ' . \strrev(\implode('.', \str_split(\strrev($whole), 3))) . ',' . $cents;
    }

    /**
     * The amount in Portuguese words. `fourteen` picks the word for 14 (`quatorze` by default).
     *
     * @throws BrasilInterfaceException invalid_input when the value is not an amount like 1234.5
     * @throws BrasilInterfaceException out_of_range when the value is one trillion or more
     */
    public static function convertToWords(string $value, Fourteen $fourteen = Fourteen::Quatorze): string
    {
        $fn = 'currency.convertToWords';
        $word = $fourteen->value;
        [$whole, $cents] = self::amountOf($fn, $value);
        if (\strlen($whole) > self::MAX_DIGITS) {
            throw new BrasilInterfaceException(ErrorKind::OutOfRange, $fn, "{$fn}: value is one trillion or more", rule: 'currency.R16');
        }
        $parts = [];
        if ($whole !== '0') {
            $parts[] = self::wholeWords($whole, $word) . ' ' . ($whole === '1' ? 'real' : 'reais');
        }
        if ($cents !== '00') {
            $parts[] = self::smallWords((int) $cents, $word) . ' ' . ($cents === '01' ? 'centavo' : 'centavos');
        }

        $text = \implode(' e ', $parts);

        return $text === '' ? 'zero reais' : $text;
    }

    /**
     * The canonical amount of a display amount: `R$ 1.234,56` is `1234.56` (currency.R20 to R23).
     *
     * @throws BrasilInterfaceException invalid_input for any other text (R20), misplaced dots (R21), a sign or a value over 256 code points (R23)
     */
    public static function parse(string $value): string
    {
        $fn = 'currency.parse';
        if (\preg_match('//u', $value) !== 1) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value is not text", rule: 'currency.R20');
        }
        $s = Normalise::bounded($value);
        if ($s === null) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value is over 256 code points", rule: 'currency.R23');
        }
        if (\preg_match(self::DISPLAY, $s, $m) !== 1) {
            $rule = 'currency.R20';
            if (\preg_match(self::GROUPED, $s) === 1) {
                $rule = 'currency.R21';
            }
            if (\str_contains($s, '-')) {
                $rule = 'currency.R23';
            }
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value is not an amount like R$ 1.234,56", rule: $rule);
        }
        $whole = \ltrim(\str_replace('.', '', $m['whole']), '0');

        return ($whole === '' ? '0' : $whole) . ".{$m['cents']}";
    }

    /**
     * The whole and the centavos of an amount: no leading zeros, and two digits of centavos.
     *
     * @return array{string, string}
     */
    private static function amountOf(string $fn, string $value): array
    {
        $s = Normalise::bounded($value);
        if ($s === null || \preg_match(self::AMOUNT, $s, $m) !== 1) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value is not an amount like 1234.5", rule: 'currency.R1');
        }

        return [$m['whole'], \str_pad($m['cents'] ?? '', 2, '0')];
    }

    /** 1 to 999 in words, `fourteen` being the word for 14. */
    private static function smallWords(int $n, string $fourteen): string
    {
        if ($n === 100) {
            return 'cem';
        }
        $words = $n >= 100 ? [self::HUNDREDS[\intdiv($n, 100)]] : [];
        $rest = $n % 100;
        if ($rest === 14) {
            $words[] = $fourteen;
        } elseif ($rest >= 20) {
            $words[] = self::TENS[\intdiv($rest, 10)];
            $words[] = self::UNITS[$rest % 10];
        } else {
            $words[] = self::UNITS[$rest];
        }

        return \implode(' e ', \array_filter($words, static fn(string $w): bool => $w !== ''));
    }

    /** A whole number of reais in words, from 1 (currency.R9 to R13). */
    private static function wholeWords(string $whole, string $fourteen): string
    {
        $padded = \str_pad($whole, self::MAX_DIGITS, '0', STR_PAD_LEFT);
        $words = '';
        foreach (self::CLASSES as $i => [$one, $many]) {
            $end = 3 * $i + 3;
            $n = (int) \substr($padded, $end - 3, 3);
            if ($n > 0) {
                $isLast = (int) \substr($padded, $end) === 0;
                $joiner = $isLast && ($n < 100 || $n % 100 === 0) ? ' e ' : ' ';
                $words .= $words === '' ? '' : $joiner;
                $words .= $n === 1 ? $one : self::smallWords($n, $fourteen) . $many;
            }
        }

        return \str_ends_with($padded, '000000') ? "{$words} de" : $words;
    }
}
