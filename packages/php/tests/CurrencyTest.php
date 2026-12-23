<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Currency;
use BrasilInterface\ErrorKind;
use BrasilInterface\Fourteen;
use PHPUnit\Framework\TestCase;

final class CurrencyTest extends TestCase
{
    public function testFormatGroupsThousandsAndPadsCents(): void
    {
        self::assertSame('R$ 0,00', Currency::format('0'));
        self::assertSame('R$ 0,50', Currency::format('0.5'));
        self::assertSame('R$ 1.234,50', Currency::format('1234.5'));
        self::assertSame('R$ 1.000.000,00', Currency::format('1000000'));
    }

    public function testWordsForTheCommonAmounts(): void
    {
        self::assertSame('um real', Currency::convertToWords('1'));
        self::assertSame('dois reais', Currency::convertToWords('2'));
        self::assertSame('um real e cinco centavos', Currency::convertToWords('1.05'));
        self::assertSame('cinquenta centavos', Currency::convertToWords('0.50'));
        self::assertSame('doze reais e cinquenta centavos', Currency::convertToWords('0012.5'));
    }

    public function testFourteenHasTwoSpellings(): void
    {
        self::assertSame('quatorze reais', Currency::convertToWords('14'));
        self::assertSame('catorze reais', Currency::convertToWords('14', Fourteen::Catorze));
        self::assertSame('duzentos e quatorze reais', Currency::convertToWords('214'));
        self::assertSame('duzentos e catorze reais', Currency::convertToWords('214', Fourteen::Catorze));
    }

    public function testHundredsAndThousands(): void
    {
        self::assertSame('cem reais', Currency::convertToWords('100'));
        self::assertSame('cento e um reais', Currency::convertToWords('101'));
        self::assertSame('cento e vinte reais', Currency::convertToWords('120'));
        self::assertSame('mil reais', Currency::convertToWords('1000'));
        self::assertSame('mil e um reais', Currency::convertToWords('1001'));
        self::assertSame('mil e cem reais', Currency::convertToWords('1100'));
        self::assertSame('cem reais e vinte centavos', Currency::convertToWords('100.20'));
    }

    public function testMillionsAndBillions(): void
    {
        self::assertSame('um milhão de reais', Currency::convertToWords('1000000'));
        self::assertSame('dois milhões de reais', Currency::convertToWords('2000000'));
        self::assertSame('um milhão e um reais', Currency::convertToWords('1000001'));
        self::assertSame(
            'um milhão duzentos e trinta e quatro mil quinhentos e sessenta e sete reais',
            Currency::convertToWords('1234567'),
        );
        self::assertSame('um bilhão de reais', Currency::convertToWords('1000000000'));
        self::assertStringStartsWith('novecentos', Currency::convertToWords('999999999999'));
    }

    public function testZeroAndCentsOnly(): void
    {
        self::assertSame('zero reais', Currency::convertToWords('0'));
        self::assertSame('zero reais', Currency::convertToWords('0.00'));
        self::assertSame('um centavo', Currency::convertToWords('0.01'));
        self::assertSame('dez centavos', Currency::convertToWords('0.10'));
    }

    public function testShapeAndRangeErrors(): void
    {
        $this->expectKind(ErrorKind::OutOfRange, fn() => Currency::convertToWords('1000000000000'));
        foreach (['-1', '1,5', '', '1.234'] as $bad) {
            $this->expectKind(ErrorKind::InvalidInput, fn() => Currency::format($bad));
        }
    }

    public function testParseGivesTheCanonicalForm(): void
    {
        self::assertSame('1234.56', Currency::parse('R$ 1.234,56'));
        self::assertSame('1234.56', Currency::parse('1.234,56'));
        self::assertSame('1234567.89', Currency::parse('R$ 1234567,89'));
        self::assertSame('0.50', Currency::parse('R$ 0,50'));
        self::assertSame('0.00', Currency::parse('R$ 00,00'));
        self::assertSame('12.00', Currency::parse("  R$ 12,00\t"));
    }

    public function testParseRulesPerShape(): void
    {
        $this->expectRule('currency.R20', fn() => Currency::parse('R$1.234,56'));
        $this->expectRule('currency.R20', fn() => Currency::parse('R$ 0,5'));
        $this->expectRule('currency.R20', fn() => Currency::parse("\xff"));
        $this->expectRule('currency.R21', fn() => Currency::parse('12.34,56'));
        $this->expectRule('currency.R23', fn() => Currency::parse('R$ -1,00'));
        $this->expectRule('currency.R23', fn() => Currency::parse(str_repeat('1', 300)));
    }

    private function expectRule(string $rule, \Closure $call): void
    {
        try {
            $call();
            self::fail('expected ' . $rule);
        } catch (BrasilInterfaceException $e) {
            self::assertSame([ErrorKind::InvalidInput, $rule], [$e->kind, $e->rule]);
        }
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

    public function testParseRejectsBytesThatAreNotUtf8(): void
    {
        try {
            Currency::parse("\xFF");
            self::fail('expected invalid_input');
        } catch (BrasilInterfaceException $e) {
            self::assertSame([ErrorKind::InvalidInput, 'currency.R20'], [$e->kind, $e->rule]);
        }
    }
}
