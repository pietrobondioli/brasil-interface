<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\LegalProcess;
use PHPUnit\Framework\TestCase;

final class LegalProcessTest extends TestCase
{
    protected function tearDown(): void
    {
        RandomScript::reset();
    }

    public function testFormatRaisesInvalidInputWithTheRuleOfTheFailedCheck(): void
    {
        $cases = [['', 'legalProcess.R1'], ['7244320-69.2025.1.00.000', 'legalProcess.R1'], ['7244320/69.2025.1.00.0000', 'legalProcess.R2']];
        foreach ($cases as [$value, $rule]) {
            try {
                LegalProcess::format($value);
                self::fail('format must raise');
            } catch (BrasilInterfaceException $e) {
                self::assertSame(ErrorKind::InvalidInput, $e->kind);
                self::assertSame('legalProcess.format', $e->function);
                self::assertSame($rule, $e->rule);
            }
        }
    }

    public function testCheckDigitsRightForTheCnjAlternativeCases(): void
    {
        // Base remainders 0, 1 and 96 also pass with DD 01, 00 and 99 (legalProcess.R5).
        self::assertTrue(LegalProcess::isValid('0000073-01.2025.8.26.0000'));
        self::assertTrue(LegalProcess::isValid('0000086-00.2025.8.26.0000'));
        self::assertTrue(LegalProcess::isValid('0000060-99.2025.8.26.0000'));
    }

    public function testGenerateInsertsTheCheckDigitsAfterTheFirstSevenDigits(): void
    {
        // Base 724432020251000000 has remainder 29 after `00`, so DD is 69.
        $base = [0, 1, 2, 2, 3, 8, 6, 2, 0, 2, 5, 1, 0, 0, 0, 0, 0, 0];
        RandomScript::use($base);
        self::assertSame('72443206920251000000', LegalProcess::generate());
        RandomScript::use($base);
        self::assertSame('7244320-69.2025.1.00.0000', LegalProcess::generate(formatted: true));
    }

    public function testGenerateIsAlwaysValidInBothForms(): void
    {
        for ($i = 0; $i < 100; $i++) {
            self::assertTrue(LegalProcess::isValid(LegalProcess::generate()));
            self::assertTrue(LegalProcess::isValid(LegalProcess::generate(formatted: true)));
        }
    }

    public function testParseReturnsTheTwentyDigits(): void
    {
        self::assertSame('72443206920251000000', LegalProcess::parse('7244320-69.2025.1.00.0000'));
        self::assertSame('72443206920251000000', LegalProcess::parse(' 72443206920251000000 '));
    }

    public function testParseRaisesInvalidInputWithRuleR1(): void
    {
        try {
            LegalProcess::parse('7244320-69.2025.1.00.000');
            self::fail('parse must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame('legalProcess.parse', $e->function);
            self::assertSame('legalProcess.R1', $e->rule);
        }
    }

    public function testGetInfoSplitsEveryPartWithLeadingZeros(): void
    {
        $info = LegalProcess::getInfo('7244320-69.2025.1.00.0000');
        self::assertSame('7244320', $info->sequence);
        self::assertSame('69', $info->checkDigits);
        self::assertSame('2025', $info->year);
        self::assertSame('1', $info->branch);
        self::assertSame('00', $info->court);
        self::assertSame('0000', $info->unit);
    }

    public function testGetInfoRaisesInvalidCheckDigitWhenModNinetySevenIsNotOne(): void
    {
        try {
            LegalProcess::getInfo('72443206820251000000');
            self::fail('getInfo must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidCheckDigit, $e->kind);
            self::assertSame('legalProcess.getInfo', $e->function);
            self::assertSame('legalProcess.R4', $e->rule);
        }
    }

    public function testGetInfoRaisesInvalidInputWithRuleR1BeforeTheCheck(): void
    {
        try {
            LegalProcess::getInfo('7244320');
            self::fail('getInfo must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame('legalProcess.R1', $e->rule);
        }
    }
}
