<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Internal;

use DateTimeImmutable;
use DateTimeZone;

/** ISO dates as day numbers (days since 1970-01-01, UTC), with no time or time zone (C-SIG-10). */
final class Isodate
{
    private const ISO = '/\A[0-9]{4}-[0-9]{2}-[0-9]{2}\z/';
    private const DAY = 86400;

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

        return \intdiv($date->getTimestamp(), self::DAY);
    }

    /** The ISO date of a day. */
    public static function isoDate(int $day): string
    {
        return self::at($day)->format('Y-m-d');
    }

    /** The same day ten years later; 29 February gives 1 March. */
    public static function tenYearsLater(int $day): int
    {
        return \intdiv(self::at($day)->modify('+10 years')->getTimestamp(), self::DAY);
    }

    private static function at(int $day): DateTimeImmutable
    {
        return new DateTimeImmutable('@' . ($day * self::DAY));
    }
}
