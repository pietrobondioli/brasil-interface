<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\PixKey;
use PHPUnit\Framework\TestCase;

final class PixKeyTest extends TestCase
{
    private const PHONE = '+5511987654321';
    private const EMAIL = 'pietro@example.com';
    private const CPF = '52998224725';
    private const CNPJ = '11222333000181';
    private const RANDOM = '123e4567-e89b-12d3-a456-426614174000';

    public function testEachTypeIsValidAndNamed(): void
    {
        foreach (['phone' => self::PHONE, 'email' => self::EMAIL, 'cpf' => self::CPF, 'cnpj' => self::CNPJ, 'random' => self::RANDOM] as $type => $key) {
            self::assertTrue(PixKey::isValid($key), $type);
            self::assertSame($type, PixKey::getInfo($key)->type);
        }
    }

    public function testTrimsTheValueFirst(): void
    {
        self::assertTrue(PixKey::isValid(" 52998224725\u{3000}"));
        self::assertSame('cpf', PixKey::getInfo("\n" . self::CPF)->type);
    }

    public function testRejectsAValueThatIsNotText(): void
    {
        self::assertFalse(PixKey::isValid("\xff"));
        self::assertFalse(PixKey::isValid(''));
        $this->expectRule('pixKey.R1', fn() => PixKey::getInfo("\xff"));
    }

    public function testPhoneNeedsAKnownDddAndAMobileNine(): void
    {
        $this->expectRule('pixKey.R2', fn() => PixKey::getInfo('+5500987654321'));
        $this->expectRule('pixKey.R2', fn() => PixKey::getInfo('+5511187654321'));
        $this->expectRule('pixKey.R2', fn() => PixKey::getInfo('+55'));
        // The DDD is digits 3 and 4: 36 is not a DDD, while the digits either side of it (53, 69) are.
        $this->expectRule('pixKey.R2', fn() => PixKey::getInfo('+5536987654321'));
    }

    public function testEmailNeedsOneAtWithParts(): void
    {
        $this->expectRule('pixKey.R9', fn() => PixKey::getInfo('a@'));
        $this->expectRule('pixKey.R9', fn() => PixKey::getInfo('@a'));
        $this->expectRule('pixKey.R9', fn() => PixKey::getInfo('a@b@c'));
    }

    public function testEmailIsPrintableAsciiOfAtMost77(): void
    {
        $this->expectRule('pixKey.R3', fn() => PixKey::getInfo('a b@example.com'));
        $this->expectRule('pixKey.R3', fn() => PixKey::getInfo(str_repeat('a', 72) . '@b.com'));
        self::assertTrue(PixKey::isValid(str_repeat('a', 71) . '@b.com'));
    }

    public function testCpfNeedsItsCheckDigitsAndElevenCharacters(): void
    {
        $this->expectRule('pixKey.R4', fn() => PixKey::getInfo('52998224726'));
        $this->expectRule('pixKey.R4', fn() => PixKey::getInfo('11111111111'));
        $this->expectRule('pixKey.R4', fn() => PixKey::getInfo('abcdefghijk'));
        // Eleven characters, twenty-two bytes: the length is counted in characters, so this is a CPF shape.
        $this->expectRule('pixKey.R4', fn() => PixKey::getInfo(str_repeat('é', 11)));
    }

    public function testCnpjIsUpperCaseAlphanumericWithItsCheckDigits(): void
    {
        $this->expectRule('pixKey.R5', fn() => PixKey::getInfo('11222333000182'));
        $this->expectRule('pixKey.R5', fn() => PixKey::getInfo('1122233300018a'));
        self::assertTrue(PixKey::isValid('12ABC34501DE35'));
        // Check digits 04 are right for this base, but the letter is lower case, so the shape fails first.
        $this->expectRule('pixKey.R5', fn() => PixKey::getInfo('a1222333000104'));
    }

    public function testRandomKeyIsLowerCaseUuidShape(): void
    {
        $this->expectRule('pixKey.R6', fn() => PixKey::getInfo('123E4567-e89b-12d3-a456-426614174000'));
        $this->expectRule('pixKey.R6', fn() => PixKey::getInfo('123e4567-e89b-12d3-a456-42661417400z'));
        $this->expectRule('pixKey.R1', fn() => PixKey::getInfo('123e4567-e89b-12d3-a456-42661417400'));
    }

    public function testOtherLengthsFailR1(): void
    {
        $this->expectRule('pixKey.R1', fn() => PixKey::getInfo('abc'));
    }

    /** The call raises invalid_input naming the rule the value fails. */
    private function expectRule(string $rule, \Closure $call): void
    {
        try {
            $call();
            self::fail('expected invalid_input');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame($rule, $e->rule);
            self::assertSame('pixKey.getInfo', $e->function);
        }
    }
}
