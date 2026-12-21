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
