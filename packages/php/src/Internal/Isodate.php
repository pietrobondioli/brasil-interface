<?php

declare(strict_types=1);

namespace BrasilInterface\Internal;

/**
 * Calendar days as integers: days since 1970-01-01 in the proleptic Gregorian calendar, with no time or
 * time zone (C-SIG-10). Civil dates convert by integer arithmetic, so no time zone is read.
 */
final class Isodate
{
    private const ISO = '/\A[0-9]{4}-[0-9]{2}-[0-9]{2}\z/';

    /** The day number of a civil date. Day 31 of a 30-day month is not checked here (see parseDay). */
    public static function fromCivil(int $year, int $month, int $day): int
    {
        $y = $month <= 2 ? $year - 1 : $year;
        $era = \intdiv($y >= 0 ? $y : $y - 399, 400);
        $yoe = $y - $era * 400;
        $doy = \intdiv(153 * ($month > 2 ? $month - 3 : $month + 9) + 2, 5) + $day - 1;
        $doe = $yoe * 365 + \intdiv($yoe, 4) - \intdiv($yoe, 100) + $doy;

        return $era * 146097 + $doe - 719468;
    }

    /**
     * The civil date of a day number, as year, month and day.
     *
     * @return array{int, int, int}
     */
    public static function civil(int $day): array
    {
        $z = $day + 719468;
        $era = \intdiv($z >= 0 ? $z : $z - 146096, 146097);
        $doe = $z - $era * 146097;
        $yoe = \intdiv($doe - \intdiv($doe, 1460) + \intdiv($doe, 36524) - \intdiv($doe, 146096), 365);
        $doy = $doe - (365 * $yoe + \intdiv($yoe, 4) - \intdiv($yoe, 100));
        $mp = \intdiv(5 * $doy + 2, 153);
        $d = $doy - \intdiv(153 * $mp + 2, 5) + 1;
        $m = $mp < 10 ? $mp + 3 : $mp - 9;

        return [$yoe + $era * 400 + ($m <= 2 ? 1 : 0), $m, $d];
    }

    /** The ISO date (YYYY-MM-DD) of a day number. */
    public static function toIso(int $day): string
    {
        [$y, $m, $d] = self::civil($day);

        return \sprintf('%04d-%02d-%02d', $y, $m, $d);
    }

    /** Whether a day is in years 0001 to 9999 (C-SIG-10). */
    public static function inRange(int $day): bool
    {
        return $day >= self::fromCivil(1, 1, 1) && $day <= self::fromCivil(9999, 12, 31);
    }

    /**
     * The day of a value that is the ISO date of a real day from 0001-01-01 to 9999-12-31, or null (C-SIG-10).
     * A date that rolls over (2026-02-30) does not print back as it came, so it is refused.
     */
    public static function parseDay(mixed $value): ?int
    {
        if (!\is_string($value) || \preg_match(self::ISO, $value) !== 1) {
            return null;
        }
        $day = self::fromCivil((int) \substr($value, 0, 4), (int) \substr($value, 5, 2), (int) \substr($value, 8, 2));

        return self::inRange($day) && self::toIso($day) === $value ? $day : null;
    }

    /** 0 for Sunday to 6 for Saturday. Day 0 (1970-01-01) was a Thursday. */
    public static function weekday(int $day): int
    {
        return ($day % 7 + 11) % 7;
    }
}
