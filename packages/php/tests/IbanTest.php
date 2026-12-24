<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Iban;
use BrasilInterface\IbanInfo;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class IbanTest extends TestCase
{
    private const VALID = 'BR1800360305000010009795493C1';
    private const HOLDER_ZERO = 'BR4500360305000010009795493C0';
    private const TYPE_ONE = 'BR450036030500001000979549311';

    public function testAcceptsAValidBrazilianIbanGroupedOrNotInAnyCase(): void
    {
        self::assertTrue(Iban::isValid(self::VALID));
        self::assertTrue(Iban::isValid('BR18 0036 0305 0000 1000 9795 493C 1'));
        self::assertTrue(Iban::isValid('br1800360305000010009795493c1'));
        self::assertTrue(Iban::isValid('BR9200000000000010000000001C1'));
    }

    public function testAcceptsAnyAsciiLetterOrDigitAsTheAccountTypeAndHolder(): void
    {
        self::assertTrue(Iban::isValid(self::HOLDER_ZERO));
        self::assertTrue(Iban::isValid(self::TYPE_ONE));
    }

    public function testRejectsAWrongCheckPairAndAPairOutOfRange(): void
    {
        self::assertFalse(Iban::isValid('BR9800360305000010009795493C1'));
        self::assertFalse(Iban::isValid('BR0000360305000010009795493C1'));
        self::assertFalse(Iban::isValid('BR0100360305000010009795493C1'));
        self::assertFalse(Iban::isValid('BR1800360305000020009795493C1'));
    }

    /** @return iterable<string, array{string}> */
    public static function notAnIban(): iterable
    {
        yield 'another country' => ['PT1800360305000010009795493C1'];
        yield 'too short' => ['BR1800360305000010009795493'];
        yield 'too long' => ['BR1800360305000010009795493C10'];
        yield 'dots' => ['BR18.0036.0305.0000.1000.9795.493C.1'];
        yield 'empty' => [''];
        yield 'over the cap' => ['BR' . str_repeat('1', 255)];
    }

    #[DataProvider('notAnIban')]
    public function testIsValidIsFalseForAnotherCountryAWrongLengthOrABadSeparator(string $value): void
    {
        self::assertFalse(Iban::isValid($value));
    }

    public function testFormatGroupsTheCanonicalFormInFours(): void
    {
        self::assertSame('BR18 0036 0305 0000 1000 9795 493C 1', Iban::format('br1800360305000010009795493c1'));
    }

    public function testParseGivesTheTwentyNineCharacterCanonicalForm(): void
    {
        self::assertSame(self::VALID, Iban::parse('BR18 0036 0305 0000 1000 9795 493C 1'));
    }

    /** @return iterable<string, array{string, string}> */
    public static function wrongShapes(): iterable
    {
        yield 'another country' => ['PT1800360305000010009795493C1', 'iban.R2'];
        yield 'too short' => ['BR1800360305000010009795493', 'iban.R1'];
        yield 'empty' => ['', 'iban.R1'];
        yield 'over the cap' => ['BR' . str_repeat('1', 255), 'iban.R1'];
        yield 'a symbol in the last place' => ['BR1800360305000010009795493C!', 'iban.R9'];
        yield 'another country, grouped' => ['PT18 0036 0305 0000 1000 9795 493C 1', 'iban.R2'];
        yield 'lower case, a symbol in the last place' => ['br1800360305000010009795493c!', 'iban.R9'];
        yield 'a letter where a digit of the account goes' => ["BR1800360305000010009795493\u{C9}1", 'iban.R8'];
    }

    public function testThePairIsTheTwoDigitsAfterTheCountryAndTheRotationUsesEveryOtherCharacter(): void
    {
        // Check pair 19 is in range; the digits 99 that a shifted pair would read are not, and the BBAN starts with 9.
        self::assertTrue(Iban::isValid('BR199000000000000000000000029'));
    }

    #[DataProvider('wrongShapes')]
    public function testFormatParseAndGetInfoRaiseInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        $this->expectInvalidInput('iban.format', $rule, fn() => Iban::format($value));
        $this->expectInvalidInput('iban.parse', $rule, fn() => Iban::parse($value));
        $this->expectInvalidInput('iban.getInfo', $rule, fn() => Iban::getInfo($value));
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
        }
    }

    public function testGetInfoReturnsTheIspbBranchAccountTypeAndHolder(): void
    {
        self::assertEquals(
            new IbanInfo('00000000', '00001', '0000000001', 'C', '1'),
            Iban::getInfo('BR9200000000000010000000001C1'),
        );
        self::assertEquals(
            new IbanInfo('00360305', '00001', '0009795493', 'C', '1'),
            Iban::getInfo('br1800360305000010009795493c1'),
        );
        self::assertSame('0', Iban::getInfo(self::HOLDER_ZERO)->holder);
        self::assertSame('1', Iban::getInfo(self::TYPE_ONE)->accountType);
    }

    /** @return iterable<string, array{string, string}> */
    public static function wrongCheckPairs(): iterable
    {
        yield 'out of range' => ['BR0000360305000010009795493C1', 'iban.R3'];
        yield 'in range, mod-97 wrong' => ['BR9800360305000010009795493C1', 'iban.R4'];
    }

    #[DataProvider('wrongCheckPairs')]
    public function testGetInfoNamesTheCheckThatFailed(string $value, string $rule): void
    {
        try {
            Iban::getInfo($value);
            self::fail('getInfo must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidCheckDigit, $e->kind);
            self::assertSame('iban.getInfo', $e->function);
            self::assertSame($rule, $e->rule);
        }
    }
}
