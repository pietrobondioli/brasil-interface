<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Cest;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class CestTest extends TestCase
{
    public function testFormatMasksSevenDigitsAsSsIiiSsWithoutCheckingTheSegmentList(): void
    {
        self::assertSame('01.001.00', Cest::format('0100100'));
        self::assertSame('01.001.00', Cest::format(' 01 001 00 '));
        self::assertSame('99.999.99', Cest::format('99.999.99'));
    }

    /** @return iterable<string, array{string, string}> */
    public static function badValues(): iterable
    {
        yield 'a short value' => ['01.001.0', 'cest.R1'];
        yield 'a letter' => ['01.001.0A', 'cest.R1'];
        yield 'a symbol' => ['01/001/00', 'cest.R3'];
        yield 'an empty value' => ['', 'cest.R1'];
        yield 'too long' => [str_repeat('1', 257), 'cest.R1'];
    }

    #[DataProvider('badValues')]
    public function testFormatAndParseRaiseInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        $this->expectInvalidInput('cest.format', $rule, fn() => Cest::format($value));
        $this->expectInvalidInput('cest.parse', $rule, fn() => Cest::parse($value));
    }

    public function testParseReturnsTheSevenDigitCanonicalForm(): void
    {
        self::assertSame('0100100', Cest::parse('01.001.00'));
        self::assertSame('0100100', Cest::parse('0100100'));
        self::assertSame('2700000', Cest::parse('27.000.00'));
    }

    public function testGetReadsTheItemsInForceAndIsNullOtherwise(): void
    {
        $info = Cest::get('03.010.00');
        self::assertNotNull($info);
        self::assertSame('0301000', $info->cest);
        self::assertCount(3, $info->items);
        self::assertSame(['2202.10.00', '2202.99.00'], $info->items[0]->ncm);
        self::assertSame('IV', $info->items[0]->annex);
        self::assertSame('10.0', $info->items[0]->item);
        self::assertSame('Refrigerante em vidro descartável', $info->items[0]->description);
        $noNcm = Cest::get('01.999.00');
        self::assertNotNull($noNcm);
        self::assertSame([], $noNcm->items[0]->ncm);
        self::assertNull(Cest::get(''));
        self::assertNull(Cest::get('99.999.99'));
        self::assertNull(Cest::get('15.000.00'));
        self::assertNull(Cest::get('01.110.00'));
        self::assertTrue(Cest::isValid('03.010.00'));
        self::assertFalse(Cest::isValid('01.110.00'));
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
}
