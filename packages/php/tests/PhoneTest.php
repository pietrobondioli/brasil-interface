<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Phone;
use PHPUnit\Framework\TestCase;

final class PhoneTest extends TestCase
{
    protected function tearDown(): void
    {
        RandomScript::reset();
    }

    /** The rule of the error a call raises, after its kind and spec id are checked. */
    private function raised(callable $call, string $fn): string
    {
        try {
            $call();
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame($fn, $e->function);
            self::assertStringStartsWith($fn . ':', $e->getMessage());

            return (string) $e->rule;
        }
        self::fail("{$fn} did not raise");
    }

    public function testFormatNamesEachFailingRule(): void
    {
        self::assertSame('phone.R2', $this->raised(fn() => Phone::format('+55 11 99999-9999'), 'phone.format'));
        self::assertSame('phone.R1', $this->raised(fn() => Phone::format('1133333'), 'phone.format'));
        self::assertSame('phone.R1', $this->raised(fn() => Phone::format("\xff1133333333"), 'phone.format'));
        self::assertSame('phone.R4', $this->raised(fn() => Phone::format('11 66666-6666'), 'phone.format'));
        self::assertSame('phone.R5', $this->raised(fn() => Phone::format('1199999999'), 'phone.format'));
    }

    public function testFormatMasksFixedAndMobile(): void
    {
        self::assertSame('11 3333-3333', Phone::format('1133333333'));
        self::assertSame('11 99999-9999', Phone::format('(11) 99999-9999'));
    }

    public function testRemoveInternationalDialingCodeRaisesForAnInvalidUtf8OrAnEmptyRest(): void
    {
        $fn = 'phone.removeInternationalDialingCode';
        self::assertSame('phone.R9', $this->raised(fn() => Phone::removeInternationalDialingCode("\xff"), $fn));
        self::assertSame('phone.R9', $this->raised(fn() => Phone::removeInternationalDialingCode(''), $fn));
        self::assertSame('phone.R9', $this->raised(fn() => Phone::removeInternationalDialingCode(" \u{a0} "), $fn));
        self::assertSame('phone.R9', $this->raised(fn() => Phone::removeInternationalDialingCode('+55'), $fn));
        self::assertSame('phone.R9', $this->raised(fn() => Phone::removeInternationalDialingCode('+55   '), $fn));
    }

    public function testRemoveInternationalDialingCodeOnlyTakesALeadingPlus55(): void
    {
        self::assertSame('11 99999-9999', Phone::removeInternationalDialingCode('  +55 11 99999-9999 '));
        self::assertSame('55 3333-3333', Phone::removeInternationalDialingCode('55 3333-3333'));
        self::assertSame('+1 (2)99999-9999', Phone::removeInternationalDialingCode('+1 (2)99999-9999'));
    }

    public function testGenerateTakesTheDddFromTheTable(): void
    {
        // Index 0 is the first DDD of the table, 11; then the subscriber digits 0 to 7 after the fixed 9.
        RandomScript::use([0, 0, 1, 2, 3, 4, 5, 6, 7]);
        self::assertSame('11901234567', Phone::generate());
    }

    public function testGenerateFormatsTheMobileMask(): void
    {
        RandomScript::use([0, 0, 1, 2, 3, 4, 5, 6, 7]);
        self::assertSame('11 90123-4567', Phone::generate(formatted: true));
    }

    public function testGenerateIsAlwaysValidInBothForms(): void
    {
        for ($i = 0; $i < 100; $i++) {
            self::assertTrue(Phone::isValid(Phone::generate()));
            self::assertTrue(Phone::isValid(Phone::generate(formatted: true)));
        }
    }
}
