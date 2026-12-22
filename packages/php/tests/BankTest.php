<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Bank;
use BrasilInterface\BankInfo;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class BankTest extends TestCase
{
    public function testGetByCodeFindsTheParticipantAfterTrimming(): void
    {
        self::assertEquals(
            new BankInfo('00000000', 'BCO DO BRASIL S.A.', '001', true, 'RSFN', 'Banco do Brasil S.A.', '2002-04-22'),
            Bank::getByCode('001'),
        );
        self::assertSame('60701190', Bank::getByCode(' 341 ')?->ispb);
        self::assertSame('CAIXA ECONOMICA FEDERAL', Bank::getByCode('104')?->shortName);
    }

    public function testGetByIspbFindsTheParticipantWithNoCodeAsNull(): void
    {
        self::assertSame('001', Bank::getByIspb('00000000')?->code);
        $bacen = Bank::getByIspb('00038166');
        self::assertNotNull($bacen);
        self::assertSame(['Bacen', null, false], [$bacen->shortName, $bacen->code, $bacen->participatesInCompe]);
        self::assertSame('Balcão B3', Bank::getByIspb(' 28719664 ')?->shortName);
    }

    /** @return iterable<string, array{string}> */
    public static function absentKeys(): iterable
    {
        yield 'absent code' => ['000'];
        yield 'short code' => ['0'];
        yield 'two digits' => ['01'];
        yield 'n/a' => ['n/a'];
        yield 'empty' => [''];
        yield 'fullwidth digits' => ['１２３'];
        yield 'over the cap' => [str_repeat('0', 257)];
    }

    #[DataProvider('absentKeys')]
    public function testGetByCodeGivesNullForAnAbsentOrMalformedKey(string $key): void
    {
        self::assertNull(Bank::getByCode($key));
    }

    /** @return iterable<string, array{string}> */
    public static function absentIspbs(): iterable
    {
        yield 'absent' => ['99999999'];
        yield 'short' => ['0000000'];
        yield 'letter' => ['0000000a'];
        yield 'empty' => [''];
    }

    #[DataProvider('absentIspbs')]
    public function testGetByIspbGivesNullForAnAbsentOrMalformedKey(string $key): void
    {
        self::assertNull(Bank::getByIspb($key));
    }

    public function testListGivesTheParticipantsInAscendingIspbOrder(): void
    {
        $everyone = Bank::list();
        self::assertCount(474, $everyone);
        self::assertSame('00000000', $everyone[0]->ispb);
        for ($i = 1; $i < count($everyone); $i++) {
            self::assertTrue($everyone[$i - 1]->ispb < $everyone[$i]->ispb);
        }
    }
}
