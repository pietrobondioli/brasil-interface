<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Cep;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class CepTest extends TestCase
{
    protected function tearDown(): void
    {
        RandomScript::reset();
    }

    public function testIsValidChecksTheShapeOnly(): void
    {
        self::assertTrue(Cep::isValid('01311-000'));
        self::assertTrue(Cep::isValid('00000000'));
        self::assertFalse(Cep::isValid('1310100'));
        self::assertFalse(Cep::isValid('01310-10a'));
    }

    public function testFormatMasksTheCanonicalForm(): void
    {
        self::assertSame('01310-100', Cep::format(' 01310100 '));
    }

    /** @return iterable<string, array{string, string}> */
    public static function badValues(): iterable
    {
        yield 'seven digits' => ['1310100', 'cep.R1'];
        yield 'empty' => ['', 'cep.R1'];
        yield 'nine digits' => ['013101000', 'cep.R1'];
        yield 'a mark' => ['01310/100', 'cep.R2'];
        yield 'a letter' => ['01310-10a', 'cep.R3'];
        yield 'a fullwidth digit' => ['０１３１０１００', 'cep.R3'];
    }

    #[DataProvider('badValues')]
    public function testFormatRaisesInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        try {
            Cep::format($value);
            self::fail('format must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame('cep.format', $e->function);
            self::assertSame($rule, $e->rule);
            self::assertNull($e->field);
        }
    }

    public function testGenerateDrawsEightDigitsAndMasksOnRequest(): void
    {
        RandomScript::use([0, 1, 2, 3, 4, 5, 6, 7]);
        self::assertSame('01234567', Cep::generate());

        RandomScript::use([9, 8, 7, 6, 5, 4, 3, 2]);
        self::assertSame('98765-432', Cep::generate(formatted: true));
    }

    public function testParseGivesTheEightDigitsWithoutTheMask(): void
    {
        self::assertSame('01310100', Cep::parse('01310-100'));
        self::assertSame('01310100', Cep::parse(' 01310.100 '));
    }

    public function testParseAndGetStateNameTheRuleOfAWrongShape(): void
    {
        $cases = [['1310100', 'cep.R1'], ['01310/100', 'cep.R2'], ['01310-10a', 'cep.R3'], ['0131a/100', 'cep.R2']];
        foreach ($cases as [$value, $rule]) {
            foreach ([static fn() => Cep::parse($value), static fn() => Cep::getState($value)] as $call) {
                try {
                    $call();
                    self::fail('expected invalid_input');
                } catch (BrasilInterfaceException $e) {
                    self::assertSame(ErrorKind::InvalidInput, $e->kind);
                    self::assertSame($rule, $e->rule);
                }
            }
        }
    }

    public function testGetStateGivesTheUfThatOwnsTheRange(): void
    {
        self::assertSame('SP', Cep::getState('01311-000')->uf);
        self::assertSame('RO', Cep::getState('78900000')->uf);
    }

    public function testGetStateRaisesOutOfRangeBelowOneMillionAndUnsupportedForAGap(): void
    {
        try {
            Cep::getState('00500-000');
            self::fail('expected out_of_range');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::OutOfRange, $e->kind);
            self::assertSame('cep.R21', $e->rule);
        }

        try {
            Cep::getState('69300-000');
            self::fail('expected unsupported');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::Unsupported, $e->kind);
            self::assertSame('cep.R20', $e->rule);
        }
    }
}
