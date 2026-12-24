<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Date;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\Attributes\Group;
use PHPUnit\Framework\TestCase;

final class DateTest extends TestCase
{
    private const UFS = [
        'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA',
        'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO',
    ];

    public function testNationalHolidays(): void
    {
        self::assertTrue(Date::isHoliday('2026-01-01'));
        self::assertTrue(Date::isHoliday('2026-12-25'));
        self::assertFalse(Date::isHoliday('2026-01-02'));
        self::assertTrue(Date::isHoliday('2026-04-03', 'SP'));
    }

    public function testBadDatesAreNotHolidays(): void
    {
        self::assertFalse(Date::isHoliday('2026-02-30'));
        self::assertFalse(Date::isHoliday('0000-01-01'));
        self::assertFalse(Date::isHoliday('2026-1-1'));
    }

    public function testStateHolidaysNeedTheirState(): void
    {
        self::assertTrue(Date::isHoliday('2026-02-17', 'RJ'));
        self::assertFalse(Date::isHoliday('2026-02-17', 'SP'));
        self::assertFalse(Date::isHoliday('2026-02-17'));
    }

    public function testGetHolidaysOfTheYearIsSortedByDateThenScope(): void
    {
        $holidays = Date::getHolidays(2026, 'RJ');
        self::assertSame('2026-01-01', $holidays[0]->date);
        $dates = array_map(static fn($h): string => $h->date, $holidays);
        $sorted = $dates;
        sort($sorted);
        self::assertSame($sorted, $dates);
        self::assertContains('RJ', array_map(static fn($h): string => $h->scope, $holidays));
    }

    /** Every UF and a wide range of years, so each rule kind (easter, SC weekday, validity windows) runs. */
    #[Group('skip-coverage')]
    public function testEveryUfAndYearRuns(): void
    {
        $unsupported = 0;
        foreach (self::UFS as $uf) {
            foreach (range(1900, 2100, 25) as $year) {
                try {
                    foreach (Date::getHolidays($year, $uf) as $holiday) {
                        self::assertTrue(Date::isHoliday($holiday->date, $uf));
                    }
                } catch (BrasilInterfaceException $e) {
                    self::assertSame(ErrorKind::Unsupported, $e->kind);
                    $unsupported++;
                }
            }
        }
        self::assertGreaterThan(0, $unsupported);
    }

    public function testEasterAndCarnivalMoveWithTheYear(): void
    {
        $names = array_map(static fn($h): string => $h->name, Date::getHolidays(2026));
        self::assertContains('Sexta-feira Santa', $names);
        self::assertTrue(Date::isHoliday('2026-04-03'));
        self::assertTrue(Date::isHoliday('2024-03-29'));
    }

    public function testSantaCatarinaNovemberTwentyFifthMovesToSunday(): void
    {
        // 2026-11-25 is a Wednesday, so the holiday moves to the Sunday after.
        self::assertTrue(Date::isHoliday('2026-11-29', 'SC'));
        self::assertFalse(Date::isHoliday('2026-11-25', 'SC'));
        // 2025-11-25 is a Tuesday; the Sunday after is 2025-11-30.
        self::assertTrue(Date::isHoliday('2025-11-30', 'SC'));
    }

    /** A UF that is not valid UTF-8 is a bad UF, not a PCRE failure (C-NORM-1). */
    public function testAUfThatIsNotValidUtf8IsInvalidArgumentNamingUf(): void
    {
        try {
            Date::isHoliday('2024-01-01', "\xff");
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidArgument, $e->kind);
            self::assertSame('uf', $e->field);
        }
    }

    public function testErrors(): void
    {
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Date::getHolidays(0));
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Date::getHolidays(10000));
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Date::getHolidays(2026, 'XX'));
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Date::isHoliday('2026-01-01', 'sp1'));
        $this->expectKind(ErrorKind::Unsupported, fn() => Date::getHolidays(2026, 'AM'));
        $this->expectKind(ErrorKind::Unsupported, fn() => Date::isHoliday('2026-12-08', 'AM'));
    }

    public function testBusinessDaysSkipWeekendsAndHolidays(): void
    {
        self::assertFalse(Date::isBusinessDay('2026-12-25'));
        self::assertFalse(Date::isBusinessDay('2026-12-26'));
        self::assertTrue(Date::isBusinessDay('2026-12-28'));
        self::assertFalse(Date::isBusinessDay('2026-02-30'));
        self::assertSame('2026-12-28', Date::addBusinessDays('2026-12-24', 1));
        self::assertSame('2026-12-24', Date::subBusinessDays('2026-12-28', 1));
        self::assertSame(1, Date::differenceInBusinessDays('2026-12-24', '2026-12-28'));
        self::assertSame(-1, Date::differenceInBusinessDays('2026-12-28', '2026-12-24'));
        self::assertSame('2007-11-14', Date::addBusinessDays('2000-01-03', 2000));
    }

    public function testBusinessDayErrors(): void
    {
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Date::addBusinessDays('2026-12-24', -1));
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Date::subBusinessDays('2026-12-24', '1'));
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Date::addBusinessDays('2026-12-24', true));
        $this->expectKind(ErrorKind::InvalidInput, fn() => Date::addBusinessDays('2026-02-30', 1));
        $this->expectKind(ErrorKind::OutOfRange, fn() => Date::addBusinessDays('9999-12-31', 1));
        $this->expectKind(ErrorKind::OutOfRange, fn() => Date::subBusinessDays('0001-01-01', 1));
        $this->expectKind(ErrorKind::InvalidInput, fn() => Date::differenceInBusinessDays('2026-12-24', '2026-02-30'));
        $this->expectKind(ErrorKind::Unsupported, fn() => Date::isBusinessDay('2026-12-24', 'AM'));
    }

    public function testAWalkThatLeavesTheCalendarStaysUnderAMemoryCeiling(): void
    {
        // Four walks past the calendar's end run in a child process without Xdebug, which would make them take
        // minutes. The walks must end with out_of_range, not with the process out of memory (8M: the autoloader
        // alone takes about 4.5M).
        $code = 'require ' . var_export(dirname(__DIR__) . '/vendor/autoload.php', true) . ';'
            . 'for ($i = 0; $i < 4; $i++) {'
            . '  try { BrasilInterface\Date::addBusinessDays("9800-01-01", 60000); exit(2); }'
            . '  catch (BrasilInterface\BrasilInterfaceException $e) {'
            . '    if ($e->kind !== BrasilInterface\ErrorKind::OutOfRange) { exit(3); }'
            . '  }'
            . '}'
            . 'echo "ok";';
        $command = 'XDEBUG_MODE=off ' . escapeshellarg(PHP_BINARY) . ' -d memory_limit=8M -r ' . escapeshellarg($code) . ' 2>&1';
        exec($command, $output, $status);
        self::assertSame(0, $status, implode("\n", $output));
        self::assertSame(['ok'], $output);
    }

    private function expectKind(ErrorKind $kind, \Closure $call): void
    {
        try {
            $call();
            self::fail('expected ' . $kind->value);
        } catch (BrasilInterfaceException $e) {
            self::assertSame($kind, $e->kind);
        }
    }
}
