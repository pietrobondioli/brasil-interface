<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Internal;

use DateInterval;
use DateTimeImmutable;
use DateTimeZone;

/** ISO dates as day numbers (days since 1970-01-01, UTC), with no time or time zone (C-SIG-10). */
final class Isodate
{
    private const ISO = '/\A[0-9]{4}-[0-9]{2}-[0-9]{2}\z/';

    /** The day of a value that is the ISO date of a real day from 0001-01-01 to 9999-12-31, or null. */
    public static function parseDay(mixed $value): ?int
    {
        if (!\is_string($value) || \preg_match(self::ISO, $value) !== 1 || $value < '0001-01-01') {
            return null;
        }
        $date = DateTimeImmutable::createFromFormat('!Y-m-d', $value, new DateTimeZone('UTC'));
        // A date that rolls over (2026-02-30) does not print back as it came, so it is refused.
        if ($date === false || $date->format('Y-m-d') !== $value) {
            return null;
        }

        return self::dayOf($date);
    }

    /** The day number of a real date from 0001-01-01 to 9999-12-31, already checked by the caller. */
    public static function ofDate(int $year, int $month, int $day): int
    {
        return self::dayOf(new DateTimeImmutable(\sprintf('%04d-%02d-%02d', $year, $month, $day), new DateTimeZone('UTC')));
    }

    /** The ISO date of a day. */
    public static function isoDate(int $day): string
    {
        return self::at($day)->format('Y-m-d');
    }

    /** The same day ten years later; 29 February gives 1 March. */
    public static function tenYearsLater(int $day): int
    {
        return self::dayOf(self::at($day)->modify('+10 years'));
    }

    /** The day number of a date: days since 1970-01-01, negative before it. Days stay small ints on 32-bit PHP. */
    private static function dayOf(DateTimeImmutable $date): int
    {
        $span = self::epoch()->diff($date);
        $days = $span->days;

        return $span->invert === 1 ? -$days : $days;
    }

    private static function at(int $day): DateTimeImmutable
    {
        $shift = new DateInterval('P' . \abs($day) . 'D');

        return $day < 0 ? self::epoch()->sub($shift) : self::epoch()->add($shift);
    }

    private static function epoch(): DateTimeImmutable
    {
        return new DateTimeImmutable('1970-01-01', new DateTimeZone('UTC'));
    }
}
