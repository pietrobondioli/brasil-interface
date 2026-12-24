<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Isodate;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Steps;

/**
 * Boleto bancario and arrecadacao codes: the 44-digit barcode and the payment line (boleto.R1 to boleto.R22).
 *
 * Text arguments are `string`: under `strict_types`, a value that is not a string raises `\TypeError` before the function runs (C-NORM-1).
 */
final class Boleto
{
    // R1, R2: 44 digits, or a line of 47 or 48; the kind (R3, R8) is checked after the shape.
    private const SHAPE = '/\A[0-9]{44}(?:[0-9]{3,4})?\z/';
    private const BARCODE = 44;
    private const SEPARATORS = '.- ';
    private const BANK_LINE = 47;
    private const SLIP_LINE = 48;
    /** The three fields of a bancario line that end in a check digit, as [start, length] (R6). */
    private const BANK_FIELDS = [[0, 10], [10, 11], [21, 11]];
    private const SLIP_BLOCKS = [0, 12, 24, 36];
    /** The four blocks of 11 digits of an arrecadacao barcode (boleto.R24). */
    private const SLIP_BARCODE_BLOCKS = [0, 11, 22, 33];
    /** The first digit of a bancario barcode, never 8 or 9 (boleto.R26, DEC-301). */
    private const BANK_FIRST = '01234567';
    private const CYCLE = 9000;

    /**
     * The 44-digit barcode of a boleto barcode or payment line.
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape
     */
    public static function parse(string $value): string
    {
        return self::barcode('boleto.parse', $value);
    }

    /**
     * The masked digitable line of a 44-digit barcode: the bancario layout (boleto.R25), or the four blocks of an
     * arrecadacao (boleto.R24). Checks the shape only, not the check digits (C-SIG-2).
     *
     * @throws BrasilInterfaceException invalid_input when the value has the wrong shape, or an arrecadacao identifier is not 6 to 9
     */
    public static function format(string $value): string
    {
        $s = self::barcode('boleto.format', $value);
        $rule = self::kindRule($s);
        if ($rule !== null) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                'boleto.format',
                'boleto.format: the identifier of an arrecadacao barcode is not 6 to 9',
                rule: $rule,
            );
        }

        return self::ldOf($s);
    }

    /**
     * A random bancario barcode of 44 digits, or its masked line. Test data only (boleto.R4, R26).
     *
     * @param bool $formatted return the masked line of boleto.R25
     */
    public static function generate(bool $formatted = false): string
    {
        $body = Digits::random(1, self::BANK_FIRST) . Digits::random(2, Digits::DIGITS) . '9' . Digits::random(1, '123456789') . Digits::random(38, Digits::DIGITS);
        $barcode = \substr($body, 0, 4) . self::bankDac($body) . \substr($body, 4);

        return $formatted ? self::ldOf($barcode) : $barcode;
    }

    /**
     * Whether the value is a boleto barcode or payment line whose check digits match.
     */
    public static function isValid(string $value): bool
    {
        $s = Normalise::canonical($value, self::SEPARATORS, self::SHAPE);

        return $s !== null && self::kindRule($s) === null && self::digitRule($s) === null;
    }

    /**
     * The fields of a barcode or payment line. `asOf` (an ISO date) picks the due-date window (boleto.R19).
     *
     * @param string|null $asOf the day the due date is read from, ISO text; today when null
     * @throws BrasilInterfaceException invalid_input when the value is not a barcode or payment line, or the due-date factor is out of range
     * @throws BrasilInterfaceException invalid_check_digit when the check digits do not match
     * @throws BrasilInterfaceException unsupported when the fields belong to bank 988, which is on hold
     * @throws BrasilInterfaceException invalid_argument when `asOf` is not an ISO date or puts the due date outside years 0001 to 9999
     */
    public static function getInfo(string $value, ?string $asOf = null): BoletoInfo
    {
        $from = self::windowStart($asOf);
        $s = self::shape('boleto.getInfo', $value);
        $rule = self::kindRule($s);
        if ($rule !== null) {
            throw self::fail(ErrorKind::InvalidInput, $rule, 'value is not a barcode or a payment line');
        }
        $rule = self::digitRule($s);
        if ($rule !== null) {
            throw self::fail(ErrorKind::InvalidCheckDigit, $rule, 'check digits do not match');
        }
        $barcode = self::barcodeOf($s);
        if (\str_starts_with($barcode, '8')) {
            return self::slipInfo($barcode);
        }
        $bankCode = \substr($barcode, 0, 3);
        if ($bankCode === '988') {
            throw self::fail(ErrorKind::Unsupported, 'boleto.R17', 'the fields of bank 988 are on hold');
        }

        return new BoletoInfo(
            type: 'bancario',
            bankCode: $bankCode,
            currency: $barcode[3],
            dueDate: self::dueDate((int) \substr($barcode, 5, 4), $from),
            amount: self::amountOf(\substr($barcode, 9, 10)),
            freeField: \substr($barcode, 19),
            segment: null,
            valueType: null,
            reference: null,
            companyId: null,
        );
    }

    /**
     * The digits of a value that has the shape of a barcode or line (boleto.R1, R2), or invalid_input for the first
     * step it breaks.
     */
    private static function shape(string $fn, string $value): string
    {
        return Normalise::canonicalOrThrow($fn, $value, self::SEPARATORS, self::SHAPE, 'boleto.R1', steps: new Steps('boleto.R2', 'boleto.R2', 'boleto.R1'));
    }

    /** The 44 digits of a barcode, or invalid_input: a payment line is boleto.R15 (the shape rules come first). */
    private static function barcode(string $fn, string $value): string
    {
        $s = self::shape($fn, $value);
        if (\strlen($s) !== self::BARCODE) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value is a payment line, not a barcode", rule: 'boleto.R15');
        }

        return $s;
    }

    /** The rule of the kind a line breaks first (boleto.R3 for a 47 starting with 8 or a 48 not), R8, or null. */
    private static function kindRule(string $s): ?string
    {
        $slip = \str_starts_with($s, '8');
        if (\strlen($s) === ($slip ? self::BANK_LINE : self::SLIP_LINE)) {
            return 'boleto.R3';
        }

        return $slip && !\str_contains('6789', $s[2]) ? 'boleto.R8' : null;
    }

    /** The rule of the first check digit that is wrong (boleto.R4, R5, R9, R10), or null when all match. */
    private static function digitRule(string $s): ?string
    {
        $barcode = self::barcodeOf($s);
        $bank = !\str_starts_with($s, '8');
        $dvAt = $bank ? 4 : 3;
        $rest = \substr($barcode, 0, $dvAt) . \substr($barcode, $dvAt + 1);
        $dv = Digits::value($barcode, $dvAt);
        if ($bank) {
            if (self::bankDac($rest) !== $dv) {
                return 'boleto.R4';
            }
            $fields = \strlen($s) === self::BANK_LINE ? self::slices($s, self::BANK_FIELDS) : [];

            return self::partsOk($fields, true) ? null : 'boleto.R5';
        }
        $mod10 = \str_contains('67', $s[2]);
        if (self::checkOf($mod10, $rest) !== $dv) {
            return 'boleto.R9';
        }
        $blocks = \strlen($s) === self::SLIP_LINE ? self::slices($s, \array_map(static fn(int $at): array => [$at, 12], self::SLIP_BLOCKS)) : [];

        return self::partsOk($blocks, $mod10) ? null : 'boleto.R10';
    }

    /** The 44 digits of the barcode behind a line, or the barcode itself (R6, R10). */
    private static function barcodeOf(string $s): string
    {
        if (\strlen($s) === self::SLIP_LINE) {
            return \implode('', self::slices($s, \array_map(static fn(int $at): array => [$at, 11], self::SLIP_BLOCKS)));
        }
        if (\strlen($s) === self::BANK_LINE) {
            return \substr($s, 0, 4) . \substr($s, 32) . \substr($s, 4, 5) . \substr($s, 10, 10) . \substr($s, 21, 10);
        }

        return $s;
    }

    /**
     * The pieces of a string as [start, length] pairs.
     *
     * @param list<array{int, int}> $spans
     * @return list<string>
     */
    private static function slices(string $s, array $spans): array
    {
        return \array_map(static fn(array $span): string => \substr($s, $span[0], $span[1]), $spans);
    }

    /** Weighted sum with weights 2 to 9 from the right, repeated (boleto.R4, R9). */
    private static function cyclicSum(string $s): int
    {
        $n = \strlen($s);
        $weights = [];
        for ($i = 0; $i < $n; $i++) {
            $weights[] = 2 + (($n - 1 - $i) % 8);
        }

        return Digits::weightedSum($s, $weights);
    }

    /** Mod-10 digit, weights 2 and 1 from the right, products above 9 summed by their digits (boleto.R5, R9). */
    private static function mod10(string $s): int
    {
        $sum = 0;
        $n = \strlen($s);
        for ($i = 0; $i < $n; $i++) {
            $product = Digits::value($s, $n - 1 - $i) * ($i % 2 === 0 ? 2 : 1);
            $sum += $product > 9 ? $product - 9 : $product;
        }

        return (10 - $sum % 10) % 10;
    }

    /** The DAC of a bancario barcode, from the 43 digits around it: 1 where mod 11 gives 0 (boleto.R4). */
    private static function bankDac(string $s): int
    {
        $dac = self::mod11Cyclic($s);

        return $dac === 0 ? 1 : $dac;
    }

    /** Mod-11 digit of the cyclic weighted sum (boleto.R4). */
    private static function mod11Cyclic(string $s): int
    {
        return Digits::mod11(self::cyclicSum($s));
    }

    /**
     * The masked digitable line of a barcode: the bancario layout (boleto.R25), or four blocks of an arrecadacao
     * (boleto.R24, R25).
     */
    private static function ldOf(string $s): string
    {
        if (\str_starts_with($s, '8')) {
            $mod10 = \str_contains('67', $s[2]);
            $blocks = [];
            foreach (self::SLIP_BARCODE_BLOCKS as $at) {
                $block = \substr($s, $at, 11);
                $blocks[] = $block . '-' . self::checkOf($mod10, $block);
            }

            return \implode(' ', $blocks);
        }
        $fields = [
            \substr($s, 0, 4) . \substr($s, 19, 5),
            \substr($s, 24, 10),
            \substr($s, 34, 10),
        ];
        [$a, $b, $c] = \array_map(static fn(string $field): string => $field . self::mod10($field), $fields);

        return Digits::mask('ddddd.ddddd', $a) . ' ' . Digits::mask('ddddd.dddddd', $b) . ' '
            . Digits::mask('ddddd.dddddd', $c) . ' ' . $s[4] . ' ' . \substr($s, 5, 14);
    }

    /** The check digit of a string: mod 10 when `$mod10`, else mod 11 of the cyclic sum. */
    private static function checkOf(bool $mod10, string $s): int
    {
        return $mod10 ? self::mod10($s) : self::mod11Cyclic($s);
    }

    /**
     * Every part ends in the check digit of the rest of it.
     *
     * @param list<string> $parts
     */
    private static function partsOk(array $parts, bool $mod10): bool
    {
        foreach ($parts as $p) {
            if (self::checkOf($mod10, \substr($p, 0, -1)) !== Digits::value($p, \strlen($p) - 1)) {
                return false;
            }
        }

        return true;
    }

    /** Digits of centavos as an amount with two decimal places (boleto.R16, R22). */
    private static function amountOf(string $cents): string
    {
        return (string) \preg_replace('/\A0+(?=[0-9])/', '', \substr($cents, 0, -2)) . '.' . \substr($cents, -2);
    }

    /** The first day of the window a due date is in: around `asOf`, or the last known cycle (boleto.R19). */
    private static function windowStart(?string $asOf): int
    {
        if ($asOf === null) {
            return Isodate::fromCivil(2025, 2, 22); // R19: factor 1000 again
        }
        $day = Isodate::parseDay($asOf);
        if ($day === null) {
            throw BrasilInterfaceException::badArgument('boleto.getInfo', 'asOf', 'C-OPT-2', 'asOf is not an ISO date');
        }

        return $day - \intdiv(self::CYCLE, 2) + 1;
    }

    /** The due date of a factor (boleto.R13, R18 to R20): the one in the 9000 days that start at `from`. */
    private static function dueDate(int $factor, int $from): ?string
    {
        if ($factor === 0) {
            return null;
        }
        if ($factor < 1000) {
            throw self::fail(ErrorKind::InvalidInput, 'boleto.R20', 'the due-date factor is not 0000 or 1000 to 9999');
        }
        $first = $from - Isodate::fromCivil(1997, 10, 7); // factor 0 (R13)
        $day = $from + ((($factor - $first) % self::CYCLE) + self::CYCLE) % self::CYCLE;
        if (!Isodate::inRange($day)) {
            throw BrasilInterfaceException::badArgument('boleto.getInfo', 'asOf', 'boleto.R19', 'asOf puts the due date outside years 0001 to 9999');
        }

        return Isodate::toIso($day);
    }

    /** The fields of an arrecadacao barcode (boleto.R21, R22). */
    private static function slipInfo(string $barcode): BoletoInfo
    {
        $segment = $barcode[1];
        $valueType = $barcode[2];
        $value = \substr($barcode, 4, 11);
        $isAmount = \str_contains('68', $valueType);
        $companyEnd = $segment === '6' ? 23 : 19;

        return new BoletoInfo(
            type: 'arrecadacao',
            bankCode: null,
            currency: null,
            dueDate: null,
            amount: $isAmount ? self::amountOf($value) : null,
            freeField: \substr($barcode, $companyEnd),
            segment: $segment,
            valueType: $valueType,
            reference: $isAmount ? null : $value,
            companyId: \substr($barcode, 15, $companyEnd - 15),
        );
    }

    private static function fail(ErrorKind $kind, string $rule, string $message): BrasilInterfaceException
    {
        return new BrasilInterfaceException($kind, 'boleto.getInfo', "boleto.getInfo: {$message}", rule: $rule);
    }
}
