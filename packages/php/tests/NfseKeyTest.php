<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\NfseKey;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class NfseKeyTest extends TestCase
{
    private const VALID = '35503082299999999000191000000000012326100000045674';
    private const ALNUM = '35503082212ABC34501DE350000000000001260700001A1B23';
    private const CPF = '355030821000600000000600000000000001260700001A1B22';
    private const BAD_CHECK = '31062001251235800000112230000000173023019580208160';

    public function testIsValidChecksTheFederalIdAndTheCheckDigit(): void
    {
        self::assertTrue(NfseKey::isValid(self::VALID));
        self::assertTrue(NfseKey::isValid(self::ALNUM), 'a CNPJ with letters');
        self::assertTrue(NfseKey::isValid(self::CPF), 'a CPF issuer, with 000 and digits');
        self::assertTrue(NfseKey::isValid(strtolower(self::ALNUM)), 'ASCII letters fold to upper case');
        self::assertFalse(NfseKey::isValid(self::BAD_CHECK), 'check digit 7, not 0');
        self::assertFalse(NfseKey::isValid(substr(self::VALID, 0, 8) . '3' . substr(self::VALID, 9)), 'federal kind 3');
        self::assertFalse(NfseKey::isValid(substr(self::CPF, 0, 9) . '001' . substr(self::CPF, 12)), 'a CPF without 000');
        self::assertFalse(NfseKey::isValid(substr(self::CPF, 0, 12) . 'A' . substr(self::CPF, 13)), 'a CPF with a letter');
    }

    /** @return iterable<string, array{string, string}> */
    public static function badValues(): iterable
    {
        yield 'empty' => ['', 'nfseKey.R1'];
        yield 'forty-nine characters' => [substr(self::VALID, 1), 'nfseKey.R1'];
        yield 'fifty-one characters' => [self::VALID . '0', 'nfseKey.R1'];
        yield 'the NFS prefix' => ['NFS' . self::VALID, 'nfseKey.R1'];
        yield 'too long' => [str_repeat('1', 257), 'nfseKey.R1'];
        yield 'a slash' => ['3550/3082299999999000191000000000012326100000045674', 'nfseKey.R2'];
        yield 'a symbol after a letter' => ['é' . substr(self::VALID, 1, 48) . '/', 'nfseKey.R2'];
        yield 'a letter at digit position 1' => ['A' . substr(self::VALID, 1), 'nfseKey.R4'];
        yield 'a lower case letter at digit position 1' => ['a' . substr(self::VALID, 1), 'nfseKey.R4'];
        yield 'a letter at digit position 24' => [substr(self::VALID, 0, 23) . 'A' . substr(self::VALID, 24), 'nfseKey.R4'];
        yield 'a fullwidth digit' => ['３' . substr(self::VALID, 1), 'nfseKey.R2'];
        yield 'a CPF issuer with a letter' => [substr(self::CPF, 0, 12) . 'A' . substr(self::CPF, 13), 'nfseKey.R5'];
        yield 'a CPF issuer without 000' => [substr(self::CPF, 0, 9) . '001' . substr(self::CPF, 12), 'nfseKey.R5'];
        yield 'federal kind 3' => [substr(self::VALID, 0, 8) . '3' . substr(self::VALID, 9), 'nfseKey.R5'];
    }

    #[DataProvider('badValues')]
    public function testParseAndGetInfoRaiseInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        $this->expectInvalidInput('nfseKey.parse', $rule, fn() => NfseKey::parse($value));
        $this->expectInvalidInput('nfseKey.getInfo', $rule, fn() => NfseKey::getInfo($value));
        self::assertFalse(NfseKey::isValid($value));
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

    public function testParseReturnsTheCanonicalKey(): void
    {
        self::assertSame(self::VALID, NfseKey::parse(self::VALID));
        self::assertSame(self::ALNUM, NfseKey::parse(strtolower(self::ALNUM)));
        self::assertSame(self::BAD_CHECK, NfseKey::parse(self::BAD_CHECK), 'parse does not check the digit');
    }

    public function testGetInfoReturnsTheFieldsOfAValidKey(): void
    {
        self::assertSame(
            [
                'municipalityCode' => '3550308',
                'environment' => '2',
                'federalIdKind' => '2',
                'federalId' => '99999999000191',
                'number' => '0000000000123',
                'yearMonth' => '2026-10',
                'series' => '00000',
                'randomCode' => '4567',
                'checkDigit' => '4',
            ],
            get_object_vars(NfseKey::getInfo(self::VALID)),
        );
        $alnum = NfseKey::getInfo(self::ALNUM);
        self::assertSame('12ABC34501DE35', $alnum->federalId);
        self::assertSame('A1B2', $alnum->randomCode);
        self::assertSame('1', NfseKey::getInfo(self::CPF)->federalIdKind);
        self::assertSame('2', NfseKey::getInfo(self::CPF)->environment);
    }

    public function testGetInfoRaisesInvalidCheckDigitWithTheRule(): void
    {
        try {
            NfseKey::getInfo(self::BAD_CHECK);
            self::fail('getInfo must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidCheckDigit, $e->kind);
            self::assertSame('nfseKey.getInfo', $e->function);
            self::assertSame('nfseKey.R8', $e->rule);
            self::assertNull($e->field);
        }
    }
}
