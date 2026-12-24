<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Internal\Random;
use BrasilInterface\Rg;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class RgTest extends TestCase
{
    protected function tearDown(): void
    {
        RandomScript::reset();
    }

    public function testSaoPauloCheckCharacterIncludingX(): void
    {
        self::assertTrue(Rg::isValid('12.030.001-1', 'SP'));
        self::assertTrue(Rg::isValid('120300011', 'SP'));
        self::assertTrue(Rg::isValid('24.598.973-0', 'SP'));
        self::assertTrue(Rg::isValid('24.598.981-X', 'SP'));
        self::assertTrue(Rg::isValid('24.598.981-x', 'SP'));
        self::assertTrue(Rg::isValid(' 12.030.001-1 ', ' sp '), 'the value and the UF are trimmed');
        self::assertFalse(Rg::isValid('12.030.001-X', 'SP'));
        self::assertFalse(Rg::isValid('12.030.001-2', 'SP'));
        self::assertFalse(Rg::isValid('24.598.98X-1', 'SP'), 'X only in the last place');
        self::assertFalse(Rg::isValid('12.030.00-1', 'SP'));
    }

    public function testRioDeJaneiroCheckDigit(): void
    {
        self::assertTrue(Rg::isValid('27998111', 'RJ'));
        self::assertTrue(Rg::isValid('2.799.811-1', 'RJ'));
        self::assertTrue(Rg::isValid('27998111', 'rj'), 'the UF is folded');
        self::assertFalse(Rg::isValid('27998112', 'RJ'));
        self::assertFalse(Rg::isValid('2799811', 'RJ'));
        self::assertFalse(Rg::isValid('2799811X', 'RJ'), 'X is not a check digit of RJ');
    }

    public function testMinasGeraisOptionalM(): void
    {
        self::assertTrue(Rg::isValid('M27998111', 'MG'));
        self::assertTrue(Rg::isValid('27998111', 'MG'));
        self::assertTrue(Rg::isValid('m27998111', 'MG'));
        self::assertFalse(Rg::isValid('MM27998111', 'MG'));
        self::assertFalse(Rg::isValid('M27998112', 'MG'));
        self::assertFalse(Rg::isValid('M2799811', 'MG'));
    }

    public function testOtherUfsHaveShapeOnlyWithCheckDigitFalse(): void
    {
        self::assertTrue(Rg::isValid('ABC123', 'AC', checkDigit: false));
        self::assertTrue(Rg::isValid('ab-12 3', 'ac', checkDigit: false), 'dots, dashes and spaces are removed');
        self::assertFalse(Rg::isValid('', 'AC', checkDigit: false));
        self::assertFalse(Rg::isValid('AB/12', 'AC', checkDigit: false), 'a slash is not a separator of RG');
    }

    public function testCheckDigitTrueForAnotherUfRaisesUnsupportedWhateverTheValue(): void
    {
        foreach (['', 'garbage', '1234567890'] as $value) {
            $this->expectKind(ErrorKind::Unsupported, fn() => Rg::isValid($value, 'RS'));
        }
    }

    public function testShapeOnlyWithCheckDigitFalseStillChecksTheShapeOfEachUf(): void
    {
        self::assertTrue(Rg::isValid('12.030.001-2', 'SP', checkDigit: false), 'the check digit is not read');
        self::assertFalse(Rg::isValid('12.030.00-1', 'SP', checkDigit: false));
        self::assertFalse(Rg::isValid('2799811X', 'RJ', checkDigit: false));
        self::assertTrue(Rg::isValid('27998112', 'RJ', checkDigit: false));
        self::assertTrue(Rg::isValid('M27998112', 'MG', checkDigit: false));
        self::assertFalse(Rg::isValid('X27998112', 'MG', checkDigit: false));
    }

    public function testAnUnknownOrNonAsciiUfIsInvalidArgumentNamingUf(): void
    {
        foreach (['XX', '', 'S', "\xff", 'ＳＰ'] as $uf) {
            try {
                Rg::isValid('120300011', $uf);
                self::fail('expected invalid_argument');
            } catch (BrasilInterfaceException $e) {
                self::assertSame(ErrorKind::InvalidArgument, $e->kind);
                self::assertSame('rg.isValid', $e->function);
                self::assertSame('uf', $e->field);
                self::assertSame('C-NORM-9', $e->rule);
            }
        }
    }

    public function testFormatMasksSaoPauloAndRioDeJaneiro(): void
    {
        self::assertSame('12.030.001-1', Rg::format('120300011', 'SP'));
        self::assertSame('24.598.981-X', Rg::format('24.598.981-x', 'SP'));
        self::assertSame('12.030.001-2', Rg::format('12.030.001-2', 'SP'), 'format does not check the digit');
        self::assertSame('2.799.811-1', Rg::format('2799811-1', 'RJ'));
    }

    public function testFormatOfMinasGeraisHasNoMaskAndGainsTheM(): void
    {
        self::assertSame('M27998111', Rg::format('27998111', 'MG'));
        self::assertSame('M27998111', Rg::format('m2799.8111', 'mg'));
    }

    public function testFormatOfOtherUfsReturnsTheNormalisedValue(): void
    {
        self::assertSame('AB12', Rg::format('ab-12 ', 'AC'));
        self::assertSame('AB12', Rg::parse('AB.12', 'AC'));
    }

    /** @return iterable<string, array{string, string, string}> */
    public static function badValues(): iterable
    {
        yield 'SP too short' => ['12.030.00-1', 'SP', 'rg.R2'];
        yield 'SP X in the middle' => ['24.598.98X-1', 'SP', 'rg.R2'];
        yield 'SP a mark' => ['12/030/001-1', 'SP', 'rg.R2'];
        yield 'RJ with an X' => ['2799811X', 'RJ', 'rg.R4'];
        yield 'RJ too long' => ['279981111', 'RJ', 'rg.R4'];
        yield 'MG without digits' => ['M', 'MG', 'rg.R6'];
        yield 'MG with two Ms' => ['MM27998111', 'MG', 'rg.R6'];
        yield 'other UF empty' => ['', 'AC', 'rg.R8'];
        yield 'other UF a mark' => ['AB/12', 'AC', 'rg.R8'];
        yield 'other UF too long' => [str_repeat('A', 257), 'AC', 'rg.R8'];
    }

    #[DataProvider('badValues')]
    public function testFormatAndParseRaiseInvalidInputWithTheRuleOfTheUf(string $value, string $uf, string $rule): void
    {
        $this->expectInvalidInput('rg.format', $rule, fn() => Rg::format($value, $uf));
        $this->expectInvalidInput('rg.parse', $rule, fn() => Rg::parse($value, $uf));
    }

    public function testFormatAndParseCheckTheUfFirst(): void
    {
        $this->expectBadUf(fn() => Rg::format('', 'XX'));
        $this->expectBadUf(fn() => Rg::parse('', 'XX'));
    }

    public function testParseReturnsTheCanonicalForm(): void
    {
        self::assertSame('120300011', Rg::parse('12.030.001-1', 'SP'));
        self::assertSame('24598981X', Rg::parse('24.598.981-x', 'sp'));
        self::assertSame('27998111', Rg::parse('2.799.811-1', 'RJ'));
        self::assertSame('M27998111', Rg::parse('27998111', 'MG'));
        self::assertSame('M27998111', Rg::parse('M27998111', 'MG'));
    }

    public function testGenerateWithAUfDrawsItsDigitsAndItsCheck(): void
    {
        RandomScript::use([0, 0, 0, 0, 0, 0, 0, 0]);
        self::assertSame('000000000', Rg::generate('SP'), 'a remainder 0 gives check 0');

        RandomScript::use([2, 4, 5, 9, 8, 9, 8, 1]);
        self::assertSame('24598981X', Rg::generate('SP'));

        RandomScript::use([2, 4, 5, 9, 8, 9, 8, 1]);
        self::assertSame('24.598.981-X', Rg::generate('SP', formatted: true));

        RandomScript::use([2, 7, 9, 9, 8, 1, 1]);
        self::assertSame('27998111', Rg::generate('rj'), 'the UF is folded');

        RandomScript::use([2, 7, 9, 9, 8, 1, 1]);
        self::assertSame('2.799.811-1', Rg::generate('RJ', formatted: true));

        RandomScript::use([2, 7, 9, 9, 8, 1, 1]);
        self::assertSame('M27998111', Rg::generate('MG'));

        RandomScript::use([2, 7, 9, 9, 8, 1, 1]);
        self::assertSame('M27998111', Rg::generate('MG', formatted: true), 'MG has no mask');
    }

    public function testGenerateWithoutAUfPicksSpRjOrMgAtRandom(): void
    {
        RandomScript::use([0, 1, 2, 0, 3, 0, 0, 0, 1]);
        self::assertSame('120300011', Rg::generate());

        RandomScript::use([0, 1, 2, 0, 3, 0, 0, 0, 1]);
        self::assertSame('12.030.001-1', Rg::generate(formatted: true));

        RandomScript::use([1, 2, 7, 9, 9, 8, 1, 1]);
        self::assertSame('27998111', Rg::generate());

        RandomScript::use([2, 2, 7, 9, 9, 8, 1, 1]);
        self::assertSame('M27998111', Rg::generate(formatted: true));
    }

    public function testGenerateTakesItsUfFromTheEndsOfTheCheckedList(): void
    {
        // The lowest draw is SP and the highest is MG: the list is SP, RJ, MG.
        Random::$source = static fn(int $min, int $max): int => $min;
        self::assertSame('000000000', Rg::generate());
        Random::$source = static fn(int $min, int $max): int => $max;
        self::assertStringStartsWith('M', Rg::generate());
    }

    public function testTheCheckDigitIsZeroWhenTheWeightedSumIsAMultipleOfTen(): void
    {
        // The weighted sum of the digits 1000004 is 10, so the check digit is 0 (rg.R5).
        self::assertTrue(Rg::isValid('10000040', 'RJ'));
        self::assertFalse(Rg::isValid('10000041', 'RJ'));
    }

    public function testGenerateRaisesForAnotherUfOrABadUf(): void
    {
        $this->expectKind(ErrorKind::Unsupported, fn() => Rg::generate('RS'));
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Rg::generate('XX'));
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Rg::generate("\xff"));

        try {
            Rg::generate('RS');
            self::fail('expected unsupported');
        } catch (BrasilInterfaceException $e) {
            self::assertSame('rg.R10', $e->rule);
        }
    }

    /** @param \Closure(): mixed $call */
    private function expectInvalidInput(string $fn, string $rule, \Closure $call): void
    {
        try {
            $call();
            self::fail("{$fn} must raise");
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame($fn, $e->function);
            self::assertSame($rule, $e->rule);
            self::assertNull($e->field);
        }
    }

    /** @param \Closure(): mixed $call */
    private function expectBadUf(\Closure $call): void
    {
        try {
            $call();
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidArgument, $e->kind);
            self::assertSame('uf', $e->field);
            self::assertSame('C-NORM-9', $e->rule);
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
}
