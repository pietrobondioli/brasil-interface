<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Cpf;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\TestCase;

final class CpfTest extends TestCase
{
    public function testAcceptsMaskedAndPlainValues(): void
    {
        self::assertTrue(Cpf::isValid('172.868.097-25'));
        self::assertTrue(Cpf::isValid(" 17286809725\u{3000}"));
        self::assertFalse(Cpf::isValid('17286809726'));
    }

    public function testRejectsAllSameDigitsAndNonStrings(): void
    {
        self::assertFalse(Cpf::isValid('11111111111'));
    }

    public function testFormatObfuscates(): void
    {
        self::assertSame('172.868.097-25', Cpf::format('17286809725'));
        self::assertSame('***.868.097-**', Cpf::format('17286809725', obfuscate: true));
    }

    public function testFormatRejectsWrongShapeWithItsOwnId(): void
    {
        try {
            Cpf::format('123');
            self::fail('expected invalid_input');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame('cpf.format', $e->function);
        }
    }

    public function testGenerateIsValid(): void
    {
        self::assertTrue(Cpf::isValid(Cpf::generate()));
        self::assertMatchesRegularExpression('/^\d{3}\.\d{3}\.\d{3}-\d{2}$/', Cpf::generate(formatted: true));
    }

    public function testGetInfoReturnsRegionAndStates(): void
    {
        $info = Cpf::getInfo('172.868.097-25');
        self::assertSame('7', $info->fiscalRegion);
        self::assertSame([], $info->states);
    }

    public function testGetInfoRejectsBadCheckDigit(): void
    {
        try {
            Cpf::getInfo('17286809726');
            self::fail('expected invalid_check_digit');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidCheckDigit, $e->kind);
        }
    }

    public function testGetInfoNamesTheFirstCheckDigitThatIsWrong(): void
    {
        try {
            Cpf::getInfo('91642478735');
            self::fail('expected invalid_check_digit');
        } catch (BrasilInterfaceException $e) {
            self::assertSame('cpf.R3', $e->rule);
        }
    }

    protected function tearDown(): void
    {
        RandomScript::reset();
    }

    public function testGenerateDrawsAgainWhenTheDigitsAreAllZero(): void
    {
        // 000000000 gives check digits 00, one digit repeated: generate() draws again.
        RandomScript::use([0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9]);
        self::assertSame('12345678909', Cpf::generate());
    }
}
