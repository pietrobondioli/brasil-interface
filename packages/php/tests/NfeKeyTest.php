<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\NfeKey;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class NfeKeyTest extends TestCase
{
    private const VALID = '35260711222333000181550010000000011000000013';
    private const ALNUM = '35260712ABC34501DE35550010000000011100000008';

    public function testIsValidChecksTheLayoutAndTheCheckDigit(): void
    {
        self::assertTrue(NfeKey::isValid(self::VALID));
        self::assertTrue(NfeKey::isValid('3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013'));
        self::assertTrue(NfeKey::isValid(self::ALNUM), 'letters in the CNPJ root of positions 7 to 18');
        self::assertTrue(NfeKey::isValid('35260712abc34501de35550010000000011100000008'), 'ASCII letters fold to upper case');
        self::assertTrue(NfeKey::isValid('35260700052998224725550010000000011100000009'), 'a CPF issuer');
        self::assertFalse(NfeKey::isValid('35260711222333000181550010000000011000000014'), 'check digit 4, not 3');
        self::assertFalse(NfeKey::isValid('3526071122233300018155001000000001100000001'), '43 characters');
        self::assertFalse(NfeKey::isValid('A5260711222333000181550010000000011000000013'), 'a letter at position 1');
    }

    /** @return iterable<string, array{string, string}> */
    public static function badValues(): iterable
    {
        yield 'empty' => ['', 'nfeKey.R1'];
        yield 'forty-three characters' => ['3526071122233300018155001000000001100000001', 'nfeKey.R1'];
        yield 'forty-five characters' => [self::VALID . '0', 'nfeKey.R1'];
        yield 'too long' => [str_repeat('1', 257), 'nfeKey.R1'];
        yield 'a slash' => ['3526/0711222333000181550010000000011000000013', 'nfeKey.R2'];
        yield 'a tab inside' => ["3526\t0711222333000181550010000000011000000013", 'nfeKey.R2'];
        yield 'a symbol after a letter' => ['é' . substr(self::VALID, 1, 42) . '/', 'nfeKey.R2'];
        yield 'a letter at digit position 1' => ['A' . substr(self::VALID, 1), 'nfeKey.R4'];
        yield 'a fullwidth digit' => ['３' . substr(self::VALID, 1), 'nfeKey.R4'];
        yield 'a superscript two' => ['²' . substr(self::VALID, 1), 'nfeKey.R4'];
    }

    #[DataProvider('badValues')]
    public function testEveryFunctionRaisesInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        $this->expectInvalidInput('nfeKey.format', $rule, fn() => NfeKey::format($value));
        $this->expectInvalidInput('nfeKey.parse', $rule, fn() => NfeKey::parse($value));
        $this->expectInvalidInput('nfeKey.getInfo', $rule, fn() => NfeKey::getInfo($value));
        self::assertFalse(NfeKey::isValid($value));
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

    public function testFormatGroupsTheKeyInFours(): void
    {
        self::assertSame(
            '3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013',
            NfeKey::format(' 35260711222333000181550010000000011000000013 '),
        );
        self::assertSame('3526 0712 ABC3 4501 DE35 5500 1000 0000 0111 0000 0008', NfeKey::format(self::ALNUM));
        self::assertSame(
            '3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0014',
            NfeKey::format('35260711222333000181550010000000011000000014'),
            'format does not check the digit',
        );
    }

    public function testParseReturnsTheCanonicalKey(): void
    {
        self::assertSame(self::VALID, NfeKey::parse('3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013'));
        self::assertSame(self::ALNUM, NfeKey::parse('35260712abc34501de35550010000000011100000008'));
        self::assertSame(
            '35260711222333000181550010000000011000000014',
            NfeKey::parse('35260711222333000181550010000000011000000014'),
            'parse does not check the digit',
        );
    }

    public function testGetInfoReturnsTheFieldsOfAValidKey(): void
    {
        self::assertSame(
            [
                'uf' => '35',
                'yearMonth' => '2026-07',
                'issuer' => '11222333000181',
                'model' => '55',
                'series' => '001',
                'number' => '000000001',
                'emissionType' => '1',
                'numericCode' => '00000001',
                'checkDigit' => '3',
            ],
            get_object_vars(NfeKey::getInfo(self::VALID)),
        );
        $alnum = NfeKey::getInfo(self::ALNUM);
        self::assertSame('12ABC34501DE35', $alnum->issuer);
        self::assertSame('10000000', $alnum->numericCode);
    }

    public function testEmissionTypeIsTheDigitAtPositionThirtyFour(): void
    {
        // Positions 33 and 34 differ here, so reading position 33 would give 2.
        self::assertSame('1', NfeKey::getInfo('35260711222333000181550010000000021000000010')->emissionType);
    }

    public function testGetInfoRaisesInvalidCheckDigitWithTheRule(): void
    {
        try {
            NfeKey::getInfo('35260711222333000181550010000000011000000014');
            self::fail('getInfo must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidCheckDigit, $e->kind);
            self::assertSame('nfeKey.getInfo', $e->function);
            self::assertSame('nfeKey.R5', $e->rule);
            self::assertNull($e->field);
        }
    }
}
