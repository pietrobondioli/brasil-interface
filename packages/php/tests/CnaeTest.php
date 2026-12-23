<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Cnae;
use BrasilInterface\CnaeInfo;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class CnaeTest extends TestCase
{
    /** @return array<array{string}> */
    public static function validValues(): array
    {
        return [
            ['4929902'], ['4929-9/02'], [' 4929902 '], ['49 29902'], ['4929 -9/ 02'], ['9700500'],
            [\str_repeat(' ', 249) . '4929902'],
        ];
    }

    /** @return array<array{string}> */
    public static function invalidValues(): array
    {
        return [
            ['0111300'], ['0000000'], [''], ['492990'], ['49.29902'], ['4929-9-02'], ['4929-9/0'], ['4929x02'],
            ["\u{FF14}\u{FF19}\u{FF12}\u{FF19}\u{FF19}\u{FF10}\u{FF12}"], ["4929\n902"], ['4929.9x2'],
            [\str_repeat('4', 257)], ["\xff4929902"],
        ];
    }

    /** @return array<array{string, string}> */
    public static function rules(): array
    {
        return [
            ['49.29902', 'cnae.R3'], ['49.29-9-02', 'cnae.R3'], ['4929-9-02', 'cnae.R3'], ['4929-9/0', 'cnae.R3'],
            ['4929_902', 'cnae.R3'], ['4929x02', 'cnae.R1'], ['4929É02', 'cnae.R1'],
            ["\u{FF14}\u{FF19}\u{FF12}\u{FF19}\u{FF19}\u{FF10}\u{FF12}", 'cnae.R1'], ["4929\n902", 'cnae.R1'],
            ['1234-56 7', 'cnae.R3'], ['1234a-5', 'cnae.R1'],
            ['492990', 'cnae.R1'], ['', 'cnae.R1'], [\str_repeat('4', 257), 'cnae.R1'], ["\xff4929902", 'cnae.R1'],
        ];
    }

    #[DataProvider('validValues')]
    public function testIsValidAcceptsSevenDigitsOrThePrintedFormWithSpaces(string $value): void
    {
        self::assertTrue(Cnae::isValid($value));
    }

    #[DataProvider('invalidValues')]
    public function testIsValidIsFalseForACodeOutsideTheTableAndForAMalformedValue(string $value): void
    {
        self::assertFalse(Cnae::isValid($value));
    }

    public function testGetReturnsTheRecordAsTheSourceServesIt(): void
    {
        self::assertEquals(
            new CnaeInfo(
                '4929902',
                'TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO, INTERMUNICIPAL, INTERESTADUAL E INTERNACIONAL',
            ),
            Cnae::get('4929-9/02'),
        );
    }

    public function testGetKeepsTheTrailingSpaceOfADescriptionAsServed(): void
    {
        self::assertSame(
            'BARES E OUTROS ESTABELECIMENTOS ESPECIALIZADOS EM SERVIR BEBIDAS, COM ENTRETENIMENTO ',
            Cnae::get('5611205')?->description,
        );
    }

    public function testGetIsNullForACodeOutsideTheTableAndForAMalformedValue(): void
    {
        self::assertNull(Cnae::get('0111300'));
        self::assertNull(Cnae::get('49.29902'));
        self::assertNull(Cnae::get(''));
    }

    public function testFormatGivesThePrintedForm(): void
    {
        self::assertSame('4929-9/02', Cnae::format('4929902'));
        self::assertSame('4929-9/02', Cnae::format('4929-9/02'));
        self::assertSame('0000-0/00', Cnae::format('0000000'));
    }

    public function testParseGivesTheSevenDigits(): void
    {
        self::assertSame('4929902', Cnae::parse('4929-9/02'));
        self::assertSame('4929902', Cnae::parse("\u{A0}4929 902\u{A0}"));
    }

    #[DataProvider('rules')]
    public function testANamedRuleIsGivenForEachWrongShape(string $value, string $rule): void
    {
        self::assertRaisesRule('cnae.parse', $rule, static fn() => Cnae::parse($value));
        self::assertRaisesRule('cnae.format', $rule, static fn() => Cnae::format($value));
    }

    private static function assertRaisesRule(string $function, string $rule, \Closure $call): void
    {
        try {
            $call();
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame($function, $e->function);
            self::assertSame($rule, $e->rule);

            return;
        }
        self::fail("{$function} accepted a wrong shape");
    }
}
