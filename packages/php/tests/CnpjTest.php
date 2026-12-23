<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Cnpj;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\TestCase;

final class CnpjTest extends TestCase
{
    public function testAlphanumericFoldsAsciiCase(): void
    {
        self::assertTrue(Cnpj::isValid('12.abc.345/01de-35'));
        self::assertSame('12.ABC.345/01DE-35', Cnpj::format('12abc34501de35'));
    }

    public function testGenerateIsValid(): void
    {
        self::assertTrue(Cnpj::isValid(Cnpj::generate()));
        self::assertMatchesRegularExpression('/\A[0-9A-Z]{14}\z/', Cnpj::generate());
    }

    public function testGetInfoSplitsRootBranchAndCheckDigits(): void
    {
        $info = Cnpj::getInfo('11.222.333/0001-81');
        self::assertSame('11222333', $info->root);
        self::assertSame('0001', $info->branch);
        self::assertSame('81', $info->checkDigits);
        $alphanumeric = Cnpj::getInfo('12abc34501de35');
        self::assertSame('12ABC345', $alphanumeric->root);
        self::assertSame('01DE', $alphanumeric->branch);
    }

    public function testGetInfoRaisesTheWrongFirstCheckDigitWithRuleR5(): void
    {
        $this->expectWrong('11222333000191', 'cnpj.R5');
    }

    public function testGetInfoRaisesTheWrongSecondCheckDigitWithRuleR6(): void
    {
        $this->expectWrong('11222333000182', 'cnpj.R6');
    }

    public function testGetInfoRaisesInvalidInputWithRuleR1BeforeTheCheckDigits(): void
    {
        try {
            Cnpj::getInfo('1122233300018');
            self::fail('getInfo must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame('cnpj.getInfo', $e->function);
            self::assertSame('cnpj.R1', $e->rule);
        }
    }

    private function expectWrong(string $value, string $rule): void
    {
        try {
            Cnpj::getInfo($value);
            self::fail('getInfo must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidCheckDigit, $e->kind);
            self::assertSame($rule, $e->rule);
        }
    }
}
