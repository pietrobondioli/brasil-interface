<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\CreditCard;
use PHPUnit\Framework\TestCase;

final class CreditCardTest extends TestCase
{
    public function testLuhnSumDecidesTheCheckDigit(): void
    {
        self::assertTrue(CreditCard::isValid('4242424242424242'));
        self::assertTrue(CreditCard::isValid('5555555555554444'), 'a doubled 5 gives 10, which is taken down to 1');
        self::assertTrue(CreditCard::isValid('378282246310005'), 'a 15-digit number');
        self::assertTrue(CreditCard::isValid('0000000000000000'), 'a sum of zero passes');
        self::assertFalse(CreditCard::isValid('4242424242424243'));
    }

    public function testLengthIsTwelveToNineteenDigits(): void
    {
        self::assertTrue(CreditCard::isValid('424242424242'), 'twelve digits');
        self::assertTrue(CreditCard::isValid('4242424242424242428'), 'nineteen digits');
        self::assertFalse(CreditCard::isValid('42424242424'), 'eleven digits');
        self::assertFalse(CreditCard::isValid('42424242424242424242'), 'twenty digits');
    }

    public function testOnlyASpaceSeparates(): void
    {
        self::assertTrue(CreditCard::isValid('4242 4242 4242 4242'));
        self::assertTrue(CreditCard::isValid('  4242424242424242  '), 'the value is trimmed');
        self::assertFalse(CreditCard::isValid('4242-4242-4242-4242'));
        self::assertFalse(CreditCard::isValid('4242.4242.4242.4242'));
    }

    public function testBadValuesAreFalseAndNeverRaise(): void
    {
        self::assertFalse(CreditCard::isValid(''));
        self::assertFalse(CreditCard::isValid('   '));
        self::assertFalse(CreditCard::isValid('4242a42424242424'));
        self::assertFalse(CreditCard::isValid('４２４２４２４２４２４２４２４２'), 'full-width digits are not digits');
        self::assertFalse(CreditCard::isValid("\xFF"), 'bytes that are not UTF-8');
        self::assertFalse(CreditCard::isValid(str_repeat('4', 257)), 'a value over the length cap');
    }
}
