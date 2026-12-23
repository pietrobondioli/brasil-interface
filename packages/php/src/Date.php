<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\DateData;
use BrasilInterface\Internal\Isodate;
use BrasilInterface\Internal\Uf;

/**
 * Brazilian national and state holidays (date.R1 to date.R14) and business days (date.R17 to date.R20). Dates are ISO text (C-SIG-10).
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
     * Whether a date is a business day: Monday to Friday and not a holiday of the scope (date.R17). A value that is not a real date is false (DEC-260).
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes
     * @throws BrasilInterfaceException unsupported when `uf` has a holiday row on hold
     */
    public static function isBusinessDay(string $date, ?string $uf = null): bool
    {
        $business = self::businessDays(self::rowsFor('date.isBusinessDay', $uf));
        $day = Isodate::parseDay($date);

        return $day !== null && $business($day);
    }

    /**
     * The n-th business day after a date. With n = 0 it returns the date (date.R18).
     *
     * @throws BrasilInterfaceException invalid_argument when `n` is not a whole number of 0 or more, or `uf` is bad
     * @throws BrasilInterfaceException invalid_input when `date` is not a real day
     * @throws BrasilInterfaceException out_of_range when the result is outside 0001-01-01 to 9999-12-31
     */
    public static function addBusinessDays(string $date, mixed $n, ?string $uf = null): string
    {
        return self::walk('date.addBusinessDays', $date, $n, $uf, 1) ?? throw self::outOfRange('date.addBusinessDays', 'date.R18');
    }

    /**
     * The n-th business day before a date. With n = 0 it returns the date (date.R19). Same errors as addBusinessDays.
     *
     * @throws BrasilInterfaceException invalid_argument when `n` is not a whole number of 0 or more, or `uf` is bad
     * @throws BrasilInterfaceException invalid_input when `date` is not a real day
     * @throws BrasilInterfaceException out_of_range when the result is outside 0001-01-01 to 9999-12-31
     */
    public static function subBusinessDays(string $date, mixed $n, ?string $uf = null): string
    {
        return self::walk('date.subBusinessDays', $date, $n, $uf, -1) ?? throw self::outOfRange('date.subBusinessDays', 'date.R19');
    }

    /**
     * The business days d with startDate < d <= endDate. Negative when endDate is before startDate (date.R20).
     *
     * @throws BrasilInterfaceException invalid_input when a date is not a real day
     * @throws BrasilInterfaceException unsupported when `uf` has a holiday row on hold
     */
    public static function differenceInBusinessDays(string $startDate, string $endDate, ?string $uf = null): int
    {
        $fn = 'date.differenceInBusinessDays';
        $business = self::businessDays(self::rowsFor($fn, $uf));
        $start = Isodate::parseDay($startDate);
        $end = Isodate::parseDay($endDate);
        if ($start === null || $end === null) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: a date is not a real day", rule: 'date.R2');
        }
        [$lo, $hi] = $start <= $end ? [$start, $end] : [$end, $start];
        $count = 0;
        for ($day = $lo + 1; $day <= $hi; $day++) {
            if ($business($day)) {
                $count++;
            }
        }

        return $start <= $end ? $count : -$count;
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

    /**
     * The business-day test of one scope's rows (date.R17). A year's holidays are read once, when a walk first reaches that year (DEC-261).
     *
     * @param list<array{string, string, ?string, ?string, string, ?string}> $rows
     * @return \Closure(int): bool
     */
    private static function businessDays(array $rows): \Closure
    {
        $years = [];

        return static function (int $day) use ($rows, &$years): bool {
            $weekday = Isodate::weekday($day);
            if ($weekday === 0 || $weekday === 6) {
                return false;
            }
            $year = Isodate::civil($day)[0];
            if (!isset($years[$year])) {
                $years[$year] = [];
                foreach ($rows as $row) {
                    $date = self::dateOf($row, $year);
                    if ($date !== null) {
                        $years[$year][$date] = true;
                    }
                }
            }

            return !isset($years[$year][Isodate::toIso($day)]);
        };
    }

    /**
     * Walk n business days from a date: forward for step 1, back for step -1 (date.R18, date.R19).
     * Options are read first, then n, then the date (C-SIG-12). Returns null when the walk leaves the calendar: the
     * caller throws, so no exception is raised while the year holidays are still alive (a leak, see the tests).
     */
    private static function walk(string $fn, string $date, mixed $n, ?string $uf, int $step): ?string
    {
        $rule = $step > 0 ? 'date.R18' : 'date.R19';
        $business = self::businessDays(self::rowsFor($fn, $uf));
        if (!\is_int($n) || $n < 0) {
            throw BrasilInterfaceException::badArgument($fn, 'n', $rule, 'n must be a whole number, 0 or more');
        }
        $day = Isodate::parseDay($date);
        if ($day === null) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: the date is not a real day", rule: 'date.R2');
        }
        // Each business day is at least one day away, so more days than are left can never be reached (DEC-261).
        $room = $step > 0 ? Isodate::fromCivil(9999, 12, 31) - $day : $day - Isodate::fromCivil(1, 1, 1);
        if ($n > $room) {
            throw self::outOfRange($fn, $rule);
        }
        $cur = $day;
        $found = 0;
        while ($found < $n) {
            $cur += $step;
            if (!Isodate::inRange($cur)) {
                return null;
            }
            if ($business($cur)) {
                $found++;
            }
        }

        return Isodate::toIso($cur);
    }

    private static function outOfRange(string $fn, string $rule): BrasilInterfaceException
    {
        return new BrasilInterfaceException(ErrorKind::OutOfRange, $fn, "{$fn}: the result is outside 0001-01-01 to 9999-12-31", rule: $rule);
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
