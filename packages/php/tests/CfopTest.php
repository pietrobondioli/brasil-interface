<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Cfop;
use BrasilInterface\CfopInfo;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class CfopTest extends TestCase
{
    public function testIsValidAcceptsTheCodesOfTheTableWithOrWithoutTheDotAndSpacesAtTheEnds(): void
    {
        self::assertTrue(Cfop::isValid('5.102'));
        self::assertTrue(Cfop::isValid('5102'));
        self::assertTrue(Cfop::isValid(' 5 102 '));
        self::assertTrue(Cfop::isValid('1.255'));
        self::assertTrue(Cfop::isValid('5.949'));
    }

    public function testIsValidRejectsGroupRowsGroupsFourAndNineAndWrongShapes(): void
    {
        self::assertFalse(Cfop::isValid('1.100'));
        self::assertFalse(Cfop::isValid('5.900'));
        self::assertFalse(Cfop::isValid('4.102'));
        self::assertFalse(Cfop::isValid('9.102'));
        self::assertFalse(Cfop::isValid('5.99'));
        self::assertFalse(Cfop::isValid('5.9999'));
        self::assertFalse(Cfop::isValid('5,102'));
        self::assertFalse(Cfop::isValid("\u{FF15}.\u{FF11}\u{FF10}\u{FF12}"), 'fullwidth digits');
        self::assertFalse(Cfop::isValid(''));
    }

    public function testIsValidGivesFalseForATooLongValue(): void
    {
        self::assertFalse(Cfop::isValid(str_repeat('5', 257)));
    }

    public function testGetReturnsTheRecordOfACode(): void
    {
        self::assertEquals(
            new CfopInfo('1.101', 'Compra para industrialização ou produção rural.', 'inbound', 'state'),
            Cfop::get('1.101'),
        );
        self::assertSame('5.102', self::info('5102')->code);
        self::assertSame('outbound', self::info('5102')->direction);
        self::assertSame('state', self::info('5102')->destination);
        self::assertSame('inbound', self::info('2.101')->direction);
        self::assertSame('otherStates', self::info('2.101')->destination);
        self::assertSame('abroad', self::info('3.101')->destination);
        self::assertSame('otherStates', self::info('6.101')->destination);
    }

    private static function info(string $value): CfopInfo
    {
        return Cfop::get($value) ?? self::fail("no record for {$value}");
    }

    public function testGetGivesTheWordingInForceOf7667(): void
    {
        self::assertEquals(
            new CfopInfo('7.667', 'Saída de combustíveis ou lubrificantes a consumidor ou usuário final.', 'outbound', 'abroad'),
            Cfop::get('7.667'),
        );
    }

    public function testGetGivesNoneForAGroupRowAnUnknownCodeAMalformedKeyAndAnEmptyValue(): void
    {
        self::assertNull(Cfop::get('1.100'));
        self::assertNull(Cfop::get('4.102'));
        self::assertNull(Cfop::get('5.9999'));
        self::assertNull(Cfop::get(''));
        self::assertNull(Cfop::get(str_repeat('5', 257)));
    }

    /** @return iterable<string, array{string, string}> */
    public static function badValues(): iterable
    {
        yield 'a short value' => ['510', 'cfop.R1'];
        yield 'a letter' => ['5x02', 'cfop.R1'];
        yield 'a symbol' => ['5,102', 'cfop.R2'];
        yield 'an empty value' => ['', 'cfop.R1'];
        yield 'too long' => [str_repeat('5', 257), 'cfop.R1'];
    }

    #[DataProvider('badValues')]
    public function testFormatAndParseRaiseInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        $this->expectInvalidInput('cfop.format', $rule, fn() => Cfop::format($value));
        $this->expectInvalidInput('cfop.parse', $rule, fn() => Cfop::parse($value));
        self::assertFalse(Cfop::isValid($value));
        self::assertNull(Cfop::get($value));
    }

    public function testFormatMasksTheCodeAsXDotXXX(): void
    {
        self::assertSame('5.102', Cfop::format('5102'));
        self::assertSame('5.102', Cfop::format(' 5 102 '));
        self::assertSame('9.102', Cfop::format('9102'));
    }

    public function testParseReturnsTheFourDigitCanonicalFormWithoutCheckingTheTable(): void
    {
        self::assertSame('5102', Cfop::parse('5.102'));
        self::assertSame('9102', Cfop::parse('9.102'));
        $this->expectInvalidInput('cfop.parse', 'cfop.R1', fn() => Cfop::parse('5.9999'));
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
