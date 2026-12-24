<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\Internal\Isodate;
use BrasilInterface\Apis\Internal\Text;
use PHPUnit\Framework\TestCase;

/** The argument helpers and the date helpers the clients share. */
final class InternalTest extends TestCase
{
    public function testTextTrimsOnlyStringsAndChecksTheUfAndCode(): void
    {
        self::assertSame('', Text::trimmed(42));
        self::assertSame('ab', Text::trimmed("\u{3000}ab\u{2028}"));
        self::assertSame('SP', Text::ufOf('x.y', ' sp '));
        self::assertSame('3550308', Text::codeOf('x.y', " 3550308\u{a0}"));
        $this->expectInvalid(fn() => Text::ufOf('x.y', 42));
        $this->expectInvalid(fn() => Text::ufOf('x.y', 'S1'));
        $this->expectInvalid(fn() => Text::ufOf('x.y', 'XX'));
        $this->expectInvalid(fn() => Text::ufOf('x.y', ''));
        $this->expectInvalid(fn() => Text::ufOf('x.y', " \u{3000} "));
        $this->expectInvalid(fn() => Text::codeOf('x.y', "  "));
        self::assertSame('', Text::trimmed("\u{a0}"));
        $this->expectInvalid(fn() => Text::codeOf('x.y', 3550308));
        $this->expectInvalid(fn() => Text::codeOf('x.y', '355030'));
    }

    public function testTheCapCountsEachInvalidByteAsOneCodePoint(): void
    {
        self::assertTrue(Text::withinCap(str_repeat("\xFF", 256)));
        self::assertFalse(Text::withinCap(str_repeat("\xFF", 257)));
        self::assertTrue(Text::withinCap(str_repeat("\u{1F600}", 256)));
        self::assertFalse(Text::withinCap(str_repeat("\u{1F600}", 257)));
    }

    public function testIsoDatesAreRealDaysInRange(): void
    {
        self::assertNull(Isodate::parseDay(42));
        self::assertNull(Isodate::parseDay('2026-1-1'));
        self::assertNull(Isodate::parseDay('0000-12-31'));
        self::assertNotNull(Isodate::parseDay('9999-12-31'));
        self::assertNull(Isodate::parseDay('10000-01-01'));
        self::assertNull(Isodate::parseDay('2026-02-30'));
        self::assertNull(Isodate::parseDay('2026-13-01'));
        self::assertNull(Isodate::parseDay('2026-00-10'));
        $leap = Isodate::parseDay('2024-02-29');
        self::assertNotNull($leap);
        self::assertSame('2024-02-29', Isodate::isoDate($leap));
        self::assertSame('0001-01-01', Isodate::isoDate(Isodate::parseDay('0001-01-01') ?? 0));
    }

    public function testDaysOfDatesPast2038AndBefore1901(): void
    {
        $day = Isodate::parseDay('2099-12-31');
        self::assertNotNull($day);
        self::assertSame('2099-12-31', Isodate::isoDate($day));
        self::assertSame('1850-06-01', Isodate::isoDate(Isodate::parseDay('1850-06-01') ?? 0));
        self::assertSame('2109-12-31', Isodate::isoDate(Isodate::tenYearsLater($day)));
    }

    public function testTenYearsLaterKeepsTheDayAndMovesLeapDayToMarch(): void
    {
        $day = Isodate::parseDay('2024-02-29');
        self::assertNotNull($day);
        self::assertSame('2034-03-01', Isodate::isoDate(Isodate::tenYearsLater($day)));
        self::assertSame('2036-06-15', Isodate::isoDate(Isodate::tenYearsLater(Isodate::parseDay('2026-06-15') ?? 0)));
    }

    private function expectInvalid(\Closure $call): void
    {
        try {
            $call();
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame(ApiErrorKind::InvalidArgument, $e->kind);
        }
    }
}
