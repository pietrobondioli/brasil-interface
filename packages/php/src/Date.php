<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\DateData;
use BrasilInterface\Internal\Isodate;
use BrasilInterface\Internal\Uf;

/**
 * Brazilian national and state holidays (date.R1 to date.R14). Dates are ISO text (C-SIG-10).
 *
 * Text arguments are `mixed` on purpose: a value that is not a string is not valid, never a `\TypeError` (C-NORM-1).
 */
final class Date
{
    /**
     * Whether a date is a holiday, nationally or in `uf` (national scope when absent).
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes
     * @throws BrasilInterfaceException unsupported when `uf` has a holiday row on hold
     */
    public static function isHoliday(string $date, ?string $uf = null): bool
    {
        $rows = self::rowsFor('date.isHoliday', $uf);
        $day = Isodate::parseDay($date);
        if ($day === null) {
            return false;
        }
        $year = Isodate::civil($day)[0];
        $iso = Isodate::toIso($day);
        foreach ($rows as $row) {
            if (self::dateOf($row, $year) === $iso) {
                return true;
            }
        }

        return false;
    }

    /**
     * The holidays of a year, nationally or in `uf` (national scope when absent).
     *
     * @return list<Holiday>
     * @throws BrasilInterfaceException invalid_argument when `year` is not 1 to 9999 or `uf` is not one of the 27 codes
     * @throws BrasilInterfaceException unsupported when `uf` has a holiday row on hold
     */
    public static function getHolidays(mixed $year, ?string $uf = null): array
    {
        $fn = 'date.getHolidays';
        $rows = self::rowsFor($fn, $uf);
        if (!\is_int($year) || $year < 1 || $year > 9999) {
            throw BrasilInterfaceException::badArgument($fn, 'year', 'date.R16', 'year must be 1 to 9999');
        }
        $found = [];
        foreach ($rows as $row) {
            $date = self::dateOf($row, $year);
            if ($date !== null) {
                $found[] = new Holiday($date, (string) $row[5], $row[0]);
            }
        }
        \usort($found, static fn(Holiday $a, Holiday $b): int => \strcmp("{$a->date} {$a->scope} {$a->name}", "{$b->date} {$b->scope} {$b->name}"));

        return $found;
    }

    /**
     * The national rows and the UF's holiday rows. A UF with a row on hold is unsupported for every date (date.R7).
     *
     * @return list<array{string, string, ?string, ?string, string, ?string}>
     */
    private static function rowsFor(string $fn, ?string $uf): array
    {
        $scope = $uf === null ? 'BR' : Uf::of($fn, $uf);
        $rows = [];
        foreach (DateData::HOLIDAYS as $row) {
            if ($row[0] === 'BR' || $row[0] === $scope) {
                $rows[] = $row;
            }
        }
        if (\in_array('unsupported', \array_column($rows, 4), true)) {
            throw new BrasilInterfaceException(ErrorKind::Unsupported, $fn, "{$fn}: the holidays of {$scope} are on hold", rule: 'date.R7');
        }

        return \array_values(\array_filter($rows, static fn(array $row): bool => $row[4] === 'holiday'));
    }

    /**
     * The ISO date a row gives in a year, or null when its law is not in force on that date (date.R5).
     *
     * @param array{string, string, ?string, ?string, string, ?string} $row
     */
    private static function dateOf(array $row, int $year): ?string
    {
        $date = Isodate::toIso(self::dayOfRule($row[1], $year));
        $from = $row[2] ?? $date;
        $until = $row[3] ?? $date;

        return $from <= $date && $date <= $until ? $date : null;
    }

    /** The day a rule gives in a year: `MM-DD`, `easter+n`, `easter-n` or `date.R13`. */
    private static function dayOfRule(string $rule, int $year): int
    {
        if (\str_starts_with($rule, 'easter')) {
            return self::easter($year) + (int) \substr($rule, 6);
        }
        if ($rule === 'date.R13') {
            // SC, 25 November: a weekday moves to the next Sunday.
            $day = Isodate::fromCivil($year, 11, 25);
            $w = Isodate::weekday($day);

            return $w === 0 || $w === 6 ? $day : $day + 7 - $w;
        }

        return Isodate::fromCivil($year, (int) \substr($rule, 0, 2), (int) \substr($rule, 3));
    }

    /** Easter Sunday of a year, as a day (date.R11: Meeus, Jones and Butcher). */
    private static function easter(int $year): int
    {
        $a = $year % 19;
        $b = \intdiv($year, 100);
        $c = $year % 100;
        $g = \intdiv($b - \intdiv($b + 8, 25) + 1, 3);
        $h = (19 * $a + $b - \intdiv($b, 4) - $g + 15) % 30;
        $l = (32 + 2 * ($b % 4) + 2 * \intdiv($c, 4) - $h - $c % 4) % 7;
        $m = \intdiv($a + 11 * $h + 22 * $l, 451);
        $n = $h + $l - 7 * $m + 114;

        return Isodate::fromCivil($year, \intdiv($n, 31), $n % 31 + 1);
    }

    private const MONTHS = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];

    /** The date in words, in lower case: 2024-03-02 is "dois de março de dois mil e vinte e quatro" (date.R22). */
    public static function convertToWords(string $value): string
    {
        $fn = 'date.convertToWords';
        if (Isodate::parseDay($value) === null) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, $fn . ': value is not an ISO date', rule: 'date.R21');
        }
        $day = (int) \substr($value, 8) === 1 ? 'primeiro' : Number::convertToWords(\substr($value, 8));
        $month = self::MONTHS[(int) \substr($value, 5, 2) - 1];

        return $day . ' de ' . $month . ' de ' . Number::convertToWords(\substr($value, 0, 4));
    }
}
