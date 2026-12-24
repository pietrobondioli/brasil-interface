<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Boleto;
use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\TestCase;

final class BoletoTest extends TestCase
{
    private const BANK = '00196100000000123450000001234567890123456789';
    private const BANK_LINE = '00190.00009 01234.567897 01234.567897 6 10000000012345';
    private const SLIP_AMOUNT = '84670000001435900240200240500024384221010811';
    private const SLIP_REFERENCE = '84750000001435900240200240500024384221010811';
    private const SLIP_COMPANY_6 = '86610000001234512345678123456789012345678901';

    public function testBankBarcodeAndLineAgree(): void
    {
        self::assertSame(self::BANK, Boleto::parse('0019 6100 0000 0012 3450 0000 0123 4567 8901 2345 6789'));
        $this->expectKind(ErrorKind::InvalidInput, fn() => Boleto::parse(self::BANK_LINE));
        self::assertTrue(Boleto::isValid(self::BANK));
        self::assertTrue(Boleto::isValid(self::BANK_LINE));
        self::assertFalse(Boleto::isValid(str_repeat('1', 44)));
    }

    public function testBankFieldsAreRead(): void
    {
        $info = Boleto::getInfo(self::BANK, '2025-02-22');
        self::assertSame('bancario', $info->type);
        self::assertSame('001', $info->bankCode);
        self::assertSame('9', $info->currency);
        self::assertSame('2025-02-22', $info->dueDate);
        self::assertSame('123.45', $info->amount);
        self::assertSame('0000001234567890123456789', $info->freeField);
        self::assertNull($info->segment);
    }

    public function testBankLineWithBrokenFieldFailsItsCheckDigit(): void
    {
        $broken = substr_replace(self::BANK_LINE, '8', 1, 1);
        self::assertFalse(Boleto::isValid($broken));
        $this->expectKind(ErrorKind::InvalidCheckDigit, fn() => Boleto::getInfo($broken));
    }

    public function testBankBarcodeNeedsItsOwnCheckDigit(): void
    {
        $wrong = substr_replace(self::BANK, (string) ((((int) self::BANK[4]) + 1) % 10), 4, 1);
        $this->expectKind(ErrorKind::InvalidCheckDigit, fn() => Boleto::getInfo($wrong));
    }

    public function testDueDateFactorZeroIsNull(): void
    {
        $barcode = self::withDv('001' . '9' . '0' . '0000' . '0000012345' . '0000001234567890123456789', 4);
        self::assertNull(Boleto::getInfo($barcode)->dueDate);
    }

    public function testDueDateFactorBelowOneThousandIsRejected(): void
    {
        $barcode = self::withDv('001' . '9' . '0' . '0999' . '0000012345' . '0000001234567890123456789', 4);
        $this->expectKind(ErrorKind::InvalidInput, fn() => Boleto::getInfo($barcode));
    }

    public function testDueDateMovesWithAsOf(): void
    {
        self::assertSame('2025-02-22', Boleto::getInfo(self::BANK)->dueDate);
        self::assertSame('2025-02-22', Boleto::getInfo(self::BANK, null)->dueDate);
        self::assertNotSame('2025-02-22', Boleto::getInfo(self::BANK, '2100-01-01')->dueDate);
    }

    public function testAsOfMustBeAnIsoDate(): void
    {
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Boleto::getInfo(self::BANK, '2025-02-30'));
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Boleto::getInfo(self::BANK, 'amanha'));
    }

    public function testBank988IsOnHold(): void
    {
        $barcode = self::withDv('988' . '0' . '0' . '0000' . '0000012345' . '0000001234567890123456789', 4);
        $this->expectKind(ErrorKind::Unsupported, fn() => Boleto::getInfo($barcode));
    }

    public function testArrecadacaoAmountAndReference(): void
    {
        $amount = Boleto::getInfo(self::SLIP_AMOUNT);
        self::assertSame('arrecadacao', $amount->type);
        self::assertSame('4', $amount->segment);
        self::assertSame('6', $amount->valueType);
        self::assertSame('143.59', $amount->amount);
        self::assertNull($amount->reference);
        self::assertSame('0200240500024384221010811', $amount->freeField);

        $reference = Boleto::getInfo(self::SLIP_REFERENCE);
        self::assertSame('7', $reference->valueType);
        self::assertNull($reference->amount);
        self::assertNotNull($reference->reference);
    }

    public function testArrecadacaoSegmentSixHasItsOwnCompanyField(): void
    {
        $info = Boleto::getInfo(self::SLIP_COMPANY_6);
        self::assertSame('6', $info->segment);
        self::assertSame('123456789012345678901', $info->freeField);
        self::assertSame('12345678', $info->companyId);
    }

    public function testArrecadacaoLineIsReadAndChecked(): void
    {
        self::assertTrue(Boleto::isValid('84670000001-7 43590024020-9 02405000243-5 84221010811-9'));
        self::assertFalse(Boleto::isValid('84680000001435900240200240500024384221010811'));
        $this->expectKind(ErrorKind::InvalidCheckDigit, fn() => Boleto::getInfo('84680000001435900240200240500024384221010811'));
    }

    public function testShapeErrors(): void
    {
        $this->expectKind(ErrorKind::InvalidInput, fn() => Boleto::getInfo('1234'));
        $this->expectKind(ErrorKind::InvalidInput, fn() => Boleto::getInfo('0019610000000012345000000123456789012345678'));
        self::assertFalse(Boleto::isValid('0019A100000000012345000000123456789012345678'));
    }

    public function testFormatMasksBothBarcodeKinds(): void
    {
        self::assertSame(self::BANK_LINE, Boleto::format(self::BANK));
        self::assertSame(self::BANK_LINE, Boleto::format('0019 6100 0000 0012 3450 0000 0123 4567 8901 2345 6789'));
        self::assertSame('84670000001-7 43590024020-9 02405000243-5 84221010811-9', Boleto::format(self::SLIP_AMOUNT));
        self::assertSame('86610000001-1 23451234567-4 81234567890-6 12345678901-5', Boleto::format(self::SLIP_COMPANY_6));
    }

    public function testFormatTakesOnlyTheBarcodeAndKnowsItsIdentifiers(): void
    {
        $this->expectKind(ErrorKind::InvalidInput, fn() => Boleto::format(self::BANK_LINE));
        $this->expectKind(ErrorKind::InvalidInput, fn() => Boleto::format('84030000001435900240200240500024384221010811'));
        try {
            Boleto::format('84030000001435900240200240500024384221010811');
            self::fail('expected invalid_input');
        } catch (BrasilInterfaceException $e) {
            self::assertSame('boleto.R8', $e->rule);
            self::assertSame('boleto.format', $e->function);
        }
    }

    /** boleto.R9, R10, M11-A: an arrecadacao block (identifier 8) whose mod 11 remainder is 1 has check digit 0. */
    public function testArrecadacaoBlockWithRemainderOneHasCheckDigitZero(): void
    {
        $line = Boleto::format('81800000008' . str_repeat('0', 33));
        self::assertSame('81800000008-0', explode(' ', $line)[0]);
    }

    public function testGenerateIsAValidBarcodeOrLine(): void
    {
        $barcode = Boleto::generate();
        self::assertMatchesRegularExpression('/\A[0-79][0-9]{43}\z/', $barcode);
        self::assertTrue(Boleto::isValid($barcode));

        $line = Boleto::generate(formatted: true);
        self::assertMatchesRegularExpression('/\A[0-9]{5}\.[0-9]{5} [0-9]{5}\.[0-9]{6} [0-9]{5}\.[0-9]{6} [0-9] [0-9]{14}\z/', $line);
        self::assertTrue(Boleto::isValid($line));
    }

    /** DEC-301: 200 draws each, plain and formatted. Every value passes isValid, and getInfo accepts it (it throws otherwise). */
    public function testGenerateDrawsValuesThatGetInfoAccepts(): void
    {
        for ($i = 0; $i < 200; $i++) {
            $barcode = Boleto::generate();
            self::assertTrue(Boleto::isValid($barcode));
            Boleto::getInfo($barcode);

            $line = Boleto::generate(formatted: true);
            self::assertTrue(Boleto::isValid($line));
            Boleto::getInfo($line);
        }
    }

    /** The amount is the 10 digits at positions 10 to 19, and a leading digit other than 0 is part of it. */
    public function testTheAmountKeepsItsLeadingDigit(): void
    {
        $barcode = self::withDv('0019' . '0' . '0000' . '1234567890' . str_repeat('0', 25), 4);
        self::assertSame('12345678.90', Boleto::getInfo($barcode)->amount);
    }

    /** The currency is position 4 of a bancario barcode, and 9 is real. */
    public function testGenerateKeepsTheRealCurrencyAtPositionFour(): void
    {
        for ($i = 0; $i < 50; $i++) {
            self::assertSame('9', Boleto::generate()[3]);
        }
    }

    /** The window of a due date opens 4499 days before asOf: its first day keeps the factor's day, the next one moves on. */
    public function testTheDueDateWindowOpensFourThousandFourHundredNinetyNineDaysBeforeAsOf(): void
    {
        self::assertSame('2025-02-22', Boleto::getInfo(self::BANK, '2037-06-18')->dueDate);
        self::assertSame('2049-10-14', Boleto::getInfo(self::BANK, '2037-06-19')->dueDate);
    }

    /** The barcode with the digit at `$at` set to the one that makes it valid. */
    private static function withDv(string $barcode, int $at): string
    {
        for ($d = 0; $d <= 9; $d++) {
            $candidate = substr_replace($barcode, (string) $d, $at, 1);
            if (Boleto::isValid($candidate)) {
                return $candidate;
            }
        }
        self::fail('no check digit fits');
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
