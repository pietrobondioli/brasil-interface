<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Date;
use BrasilInterface\ErrorKind;
use BrasilInterface\Holiday;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

/** The edges of the calendar: the year range, the walks at the first and last day, the SC day and Easter. */
final class DateEdgeTest extends TestCase
{
    public function testTheYearRangeIsOneTo9999(): void
    {
        self::assertNotEmpty(Date::getHolidays(1));
        self::assertNotEmpty(Date::getHolidays(9999));
        $this->assertKind(ErrorKind::InvalidArgument, fn() => Date::getHolidays(0));
        $this->assertKind(ErrorKind::InvalidArgument, fn() => Date::getHolidays(10000));
    }

    public function testTheNationalHolidaysOf2024(): void
    {
        self::assertSame(
            ['2024-01-01', '2024-03-29', '2024-04-21', '2024-05-01', '2024-09-07', '2024-10-12', '2024-11-02', '2024-11-15', '2024-11-20', '2024-12-25'],
            self::datesOf(Date::getHolidays(2024)),
        );
    }

    public function testAWalkThatLandsOnTheLastDayIsInRange(): void
    {
        self::assertSame('9999-12-31', Date::addBusinessDays('9999-12-30', 1));
    }

    public function testAForwardWalkIsNotLimitedByTheDaysBeforeItsStart(): void
    {
        // Four days lie before 0001-01-05, but five business days forward still land in the calendar.
        self::assertSame('0001-01-12', Date::addBusinessDays('0001-01-05', 5));
    }

    public function testAWalkBackThroughTheFirstDayIsOutOfRangeWhenItIsAHoliday(): void
    {
        // 0001-01-01 is a holiday, so the second business day before 0001-01-03 is off the calendar (date.R19).
        $this->assertKind(ErrorKind::OutOfRange, fn() => Date::subBusinessDays('0001-01-03', 2));
        self::assertSame('0001-01-02', Date::subBusinessDays('0001-01-05', 3));
    }

    public function testSantaCatarinaDayStaysOnASundayOrSaturdayAndOtherwiseMovesToTheNextSunday(): void
    {
        $dates = [
            2018 => '2018-11-25', // Sunday
            2023 => '2023-11-25', // Saturday
            2020 => '2020-11-29', // Wednesday
            2021 => '2021-11-28', // Thursday
            2022 => '2022-11-27', // Friday
            2024 => '2024-12-01', // Monday
            2025 => '2025-11-30', // Tuesday
        ];
        foreach ($dates as $year => $date) {
            self::assertContains($date, self::datesOf(Date::getHolidays($year, 'SC')), (string) $year);
        }
    }

    /** @return iterable<string, array{int, string}> */
    public static function goodFridays(): iterable
    {
        // Easter minus two days. 1954, 1981 and 2049 take the branch where the month term is 1; 1707, 3165, 6422 and 7515
        // are where one changed constant in the formula moves Easter.
        yield '1707' => [1707, '1707-04-22'];
        yield '1818' => [1818, '1818-03-20'];
        yield '1954' => [1954, '1954-04-16'];
        yield '1981' => [1981, '1981-04-17'];
        yield '2000' => [2000, '2000-04-21'];
        yield '2024' => [2024, '2024-03-29'];
        yield '2025' => [2025, '2025-04-18'];
        yield '2038' => [2038, '2038-04-23'];
        yield '2049' => [2049, '2049-04-16'];
        yield '2100' => [2100, '2100-03-26'];
        yield '3165' => [3165, '3165-04-16'];
        yield '6422' => [6422, '6422-04-01'];
        yield '7515' => [7515, '7515-04-23'];
        yield '9999' => [9999, '9999-03-26'];
    }

    #[DataProvider('goodFridays')]
    public function testGoodFridayIsTwoDaysBeforeEaster(int $year, string $friday): void
    {
        self::assertContains($friday, self::datesOf(Date::getHolidays($year)));
    }

    private function assertKind(ErrorKind $kind, \Closure $call): void
    {
        try {
            $call();
        } catch (BrasilInterfaceException $e) {
            self::assertSame($kind, $e->kind);

            return;
        }
        self::fail("expected {$kind->value}");
    }

    /** The walk over a new year skips its holiday, and a difference counts backwards with a minus sign. */
    public function testTheWalkCrossesNewYearAndTheDifferenceIsSigned(): void
    {
        self::assertSame('2001-01-02', Date::addBusinessDays('2000-12-29', 1));
        self::assertSame(2, Date::differenceInBusinessDays('2025-12-30', '2026-01-02'));
        self::assertSame(-2, Date::differenceInBusinessDays('2026-01-02', '2025-12-30'));
    }

    /**
     * @param list<Holiday> $holidays
     * @return list<string>
     */
    private static function datesOf(array $holidays): array
    {
        return \array_map(static fn(Holiday $h): string => $h->date, $holidays);
    }
}
