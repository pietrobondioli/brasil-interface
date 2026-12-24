<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Internal\Isodate;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

/** The civil calendar at the days where a constant of the formula decides the date, and the text parseDay reads. */
final class IsodateEdgeTest extends TestCase
{
    /** @return iterable<string, array{int, int, int}> */
    public static function civilDays(): iterable
    {
        // February of the first years: the day count where 365 and 364 give different dates.
        yield '0001-02-28' => [1, 2, 28];
        yield '0002-02-27' => [2, 2, 27];
        yield '0002-02-28' => [2, 2, 28];
    }

    #[DataProvider('civilDays')]
    public function testCivilGivesBackTheDayItCameFrom(int $year, int $month, int $day): void
    {
        self::assertSame([$year, $month, $day], Isodate::civil(Isodate::fromCivil($year, $month, $day)));
    }

    public function testParseDayReadsTheMonthAndTheDayOfTwoDigits(): void
    {
        self::assertSame(Isodate::fromCivil(2024, 10, 12), Isodate::parseDay('2024-10-12'));
        self::assertSame(Isodate::fromCivil(2024, 12, 25), Isodate::parseDay('2024-12-25'));
    }

    public function testParseDayIsNullForAValueThatIsNotText(): void
    {
        self::assertNull(Isodate::parseDay(5));
        self::assertNull(Isodate::parseDay(null));
    }
}
