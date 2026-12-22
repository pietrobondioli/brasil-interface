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

    public function testFormatRaisesInvalidInputWithRuleR1(): void
    {
        foreach (['', '0122386/69.2025.1.00.0000', '0122386-69.2025.1.00.000'] as $value) {
            try {
                LegalProcess::format($value);
                self::fail('format must raise');
            } catch (BrasilInterfaceException $e) {
                self::assertSame(ErrorKind::InvalidInput, $e->kind);
                self::assertSame('legalProcess.format', $e->function);
                self::assertSame('legalProcess.R1', $e->rule);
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
        // Base 012238620251000000 has remainder 29 after `00`, so DD is 69.
        $base = [0, 1, 2, 2, 3, 8, 6, 2, 0, 2, 5, 1, 0, 0, 0, 0, 0, 0];
        RandomScript::use($base);
        self::assertSame('01223866920251000000', LegalProcess::generate());
        RandomScript::use($base);
        self::assertSame('0122386-69.2025.1.00.0000', LegalProcess::generate(formatted: true));
    }

    public function testGenerateIsAlwaysValidInBothForms(): void
    {
        for ($i = 0; $i < 100; $i++) {
            self::assertTrue(LegalProcess::isValid(LegalProcess::generate()));
            self::assertTrue(LegalProcess::isValid(LegalProcess::generate(formatted: true)));
        }
    }
}
