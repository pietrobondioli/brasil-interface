<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Fourteen;
use BrasilInterface\Gender;
use BrasilInterface\Number;
use PHPUnit\Framework\TestCase;

final class NumberTest extends TestCase
{
    public function testWritesSmallNumbersWithTheJoinE(): void
    {
        self::assertSame('zero', Number::convertToWords('0'));
        self::assertSame('dezenove', Number::convertToWords('19'));
        self::assertSame('vinte e um', Number::convertToWords('21'));
        self::assertSame('cento e um', Number::convertToWords('101'));
        self::assertSame('novecentos e noventa e nove', Number::convertToWords('999'));
    }

    public function testWritesThousandsMillionsAndBillions(): void
    {
        self::assertSame('mil duzentos e cinco', Number::convertToWords('1205'));
        self::assertSame('mil e um', Number::convertToWords('1001'));
        self::assertSame('um milhão e cem', Number::convertToWords('1000100'));
        self::assertSame('dois milhões', Number::convertToWords('2000000'));
        self::assertSame('dois bilhões', Number::convertToWords('2000000000'));
        self::assertSame('cinco bilhões', Number::convertToWords('5000000000'));
        self::assertSame(
            'quatro bilhões duzentos e noventa e quatro milhões novecentos e sessenta e sete mil duzentos e noventa e seis',
            Number::convertToWords('4294967296'),
        );
    }

    public function testFourteenTakesEitherSpelling(): void
    {
        self::assertSame('quatorze', Number::convertToWords('14'));
        self::assertSame('catorze', Number::convertToWords('14', fourteen: Fourteen::Catorze));
        self::assertSame('duzentos e catorze', Number::convertToWords('214', fourteen: Fourteen::Catorze));
    }

    public function testFeminineTurnsTheUnitsAndTheHundredsFeminineBeforeMil(): void
    {
        self::assertSame('uma', Number::convertToWords('1', gender: Gender::Feminine));
        self::assertSame('duas', Number::convertToWords('2', gender: Gender::Feminine));
        self::assertSame('duzentas e duas', Number::convertToWords('202', gender: Gender::Feminine));
        self::assertSame('duas mil', Number::convertToWords('2000', gender: Gender::Feminine));
        self::assertSame('dois milhões', Number::convertToWords('2000000', gender: Gender::Feminine));
    }

    public function testStripsSpacesAndLeadingZeros(): void
    {
        self::assertSame('sete', Number::convertToWords("  007\t"));
        self::assertSame('zero', Number::convertToWords('000'));
    }

    public function testShapeAndRangeErrors(): void
    {
        foreach (['', '1 2', '1,5', '-1', '1a'] as $bad) {
            $this->expectError(ErrorKind::InvalidInput, 'number.R1', fn() => Number::convertToWords($bad));
        }
        $this->expectError(ErrorKind::InvalidInput, 'number.R1', fn() => Number::convertToWords("\xff"));
        $this->expectError(ErrorKind::InvalidInput, 'number.R2', fn() => Number::convertToWords(str_repeat('1', 257)));
        $this->expectError(ErrorKind::OutOfRange, 'number.R10', fn() => Number::convertToWords('1000000000000'));
    }

    private function expectError(ErrorKind $kind, string $rule, \Closure $call): void
    {
        try {
            $call();
            self::fail('expected ' . $kind->value);
        } catch (BrasilInterfaceException $e) {
            self::assertSame([$kind, $rule], [$e->kind, $e->rule]);
        }
    }

    public function testANonUtf8ValueOverTheCapIsStillR1(): void
    {
        // The cap is a rule for text. Not UTF-8 is not text, so R1 even when the bytes are more than 256.
        $this->expectError(ErrorKind::InvalidInput, 'number.R1', static fn() => Number::convertToWords("\xFF" . str_repeat('a', 300)));
    }

    public function testBytesThatAreNotUtf8AreNotDigits(): void
    {
        try {
            Number::convertToWords("\xFF");
            self::fail('expected invalid_input');
        } catch (BrasilInterfaceException $e) {
            self::assertSame([ErrorKind::InvalidInput, 'number.R1'], [$e->kind, $e->rule]);
        }
    }
}
