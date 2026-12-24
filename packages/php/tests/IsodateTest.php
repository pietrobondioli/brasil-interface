<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Internal\Isodate;
use PHPUnit\Framework\TestCase;

final class IsodateTest extends TestCase
{
    public function testUnixEpochIsDayZero(): void
    {
        self::assertSame(0, Isodate::fromCivil(1970, 1, 1));
        self::assertSame([1970, 1, 1], Isodate::civil(0));
        self::assertSame('1969-12-31', Isodate::toIso(-1));
    }

    public function testDaysBeforeYearZeroRoundTrip(): void
    {
        foreach ([[-1, 3, 1], [-400, 2, 29], [-1, 12, 31]] as [$y, $m, $d]) {
            self::assertSame([$y, $m, $d], Isodate::civil(Isodate::fromCivil($y, $m, $d)));
        }
    }

    public function testYearZeroAndTheDayBeforeFourHundredYearsBackAreCivilDays(): void
    {
        self::assertSame('0000-03-01', Isodate::toIso(Isodate::fromCivil(0, 3, 1)));
        // The first day of the 400-year cycle that starts at year -400: the era boundary for negative days.
        self::assertSame([-400, 3, 1], Isodate::civil(Isodate::fromCivil(-400, 3, 1)));
        // The day just before year 0's March: 29 February of the leap year 0, one day below the era boundary.
        self::assertSame([0, 2, 29], Isodate::civil(-719469));
    }

    public function testEveryDayFromYear1600To2400IsTheProlepticCalendarDay(): void
    {
        $date = new \DateTimeImmutable('1600-01-01', new \DateTimeZone('UTC'));
        $wrong = 0;
        for ($day = Isodate::fromCivil(1600, 1, 1); $day <= Isodate::fromCivil(2400, 12, 31); $day++) {
            $wrong += Isodate::toIso($day) === $date->format('Y-m-d') ? 0 : 1;
            $date = $date->modify('+1 day');
        }
        self::assertSame(0, $wrong);
    }

    public function testWeekdayOfKnownDays(): void
    {
        self::assertSame(4, Isodate::weekday(0));
        self::assertSame(0, Isodate::weekday(3));
        self::assertSame(2, Isodate::weekday(-2));
    }

    public function testRangeIsYearsOneToNineThousandNineNineNine(): void
    {
        self::assertTrue(Isodate::inRange(Isodate::fromCivil(1, 1, 1)));
        self::assertFalse(Isodate::inRange(Isodate::fromCivil(0, 12, 31)));
        self::assertFalse(Isodate::inRange(Isodate::fromCivil(10000, 1, 1)));
    }
}
