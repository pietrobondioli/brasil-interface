<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Internal\Isodate;
use PHPUnit\Framework\Attributes\Group;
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

    /** Every day of 1600 to 2400. Skip-coverage: it runs without the driver; testMonthEdgesAndNeighbours is its covered form. */
    #[Group('skip-coverage')]
    public function testEveryDayFromYear1600To2400IsTheProlepticCalendarDay(): void
    {
        $date = new \DateTimeImmutable('1600-01-01', new \DateTimeZone('UTC'));
        $end = Isodate::fromCivil(2400, 12, 31);
        $wrong = 0;
        for ($day = Isodate::fromCivil(1600, 1, 1); $day <= $end; $day++) {
            $wrong += Isodate::toIso($day) === $date->format('Y-m-d') ? 0 : 1;
            $date = $date->modify('+1 day');
        }
        self::assertSame(0, $wrong);
    }

    /**
     * The sweep's rule on the days that decide it: the first and last day of every month, and the days either side,
     * in the years at each century and the leap years beside them (the 400-year cycle starts at 1600 and 2000).
     */
    public function testMonthEdgesAndNeighbours(): void
    {
        $utc = new \DateTimeZone('UTC');
        foreach ([1600, 1700, 1800, 1900, 1904, 2000, 2100, 2400] as $year) {
            for ($month = 1; $month <= 12; $month++) {
                $first = new \DateTimeImmutable(sprintf('%04d-%02d-01', $year, $month), $utc);
                foreach ([0, (int) $first->format('t') - 1] as $offset) {
                    $date = $first->modify("+{$offset} days");
                    $day = Isodate::fromCivil($year, $month, $offset + 1);
                    foreach ([-1, 0, 1] as $step) {
                        self::assertSame(
                            $date->modify(sprintf('%+d days', $step))->format('Y-m-d'),
                            Isodate::toIso($day + $step),
                        );
                    }
                }
            }
        }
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
