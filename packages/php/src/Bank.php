<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\BankData;
use BrasilInterface\Internal\Normalise;

/** The STR participants (bank.R1 to bank.R8): lookups by clearing code or ISPB, and the list in ISPB order. */
final class Bank
{
    private const CODE = '/\A[0-9]{3}\z/';
    private const ISPB = '/\A[0-9]{8}\z/';

    /** @var array<array-key, BankInfo>|null the record of each clearing code, built on first use */
    private static ?array $byCode = null;
    /** @var array<array-key, BankInfo>|null the record of each ISPB, built on first use */
    private static ?array $byIspb = null;

    /** The participant with this 3-digit clearing code, or null when absent or malformed (C-NULL-1). */
    public static function getByCode(string $code): ?BankInfo
    {
        $s = Normalise::canonical($code, '', self::CODE);
        if ($s === null) {
            return null; // a row with no code has null, which must not match
        }

        return self::byCode()[$s] ?? null;
    }

    /** The participant with this 8-digit ISPB, or null when absent or malformed (C-NULL-1). */
    public static function getByIspb(string $ispb): ?BankInfo
    {
        $s = Normalise::canonical($ispb, '', self::ISPB);
        if ($s === null) {
            return null;
        }

        return self::byIspb()[$s] ?? null;
    }

    /** @return array<array-key, BankInfo> */
    private static function byCode(): array
    {
        if (self::$byCode === null) {
            self::$byCode = [];
            foreach (BankData::BANKS as [$ispb, $shortName, $code, $compe, $mainAccess, $fullName, $startDate]) {
                // a row with no code is keyed by '', which no code matches
                self::$byCode[$code ?? ''] = self::info($ispb, $shortName, $code, $compe, $mainAccess, $fullName, $startDate);
            }
        }

        return self::$byCode;
    }

    /** @return array<array-key, BankInfo> */
    private static function byIspb(): array
    {
        if (self::$byIspb === null) {
            self::$byIspb = [];
            foreach (BankData::BANKS as [$ispb, $shortName, $code, $compe, $mainAccess, $fullName, $startDate]) {
                self::$byIspb[$ispb] = self::info($ispb, $shortName, $code, $compe, $mainAccess, $fullName, $startDate);
            }
        }

        return self::$byIspb;
    }

    /**
     * All 474 participants, in ascending ISPB order (bank.R7).
     *
     * @return list<BankInfo>
     */
    public static function list(): array
    {
        $all = [];
        foreach (BankData::BANKS as [$ispb, $shortName, $code, $compe, $mainAccess, $fullName, $startDate]) {
            $all[] = self::info($ispb, $shortName, $code, $compe, $mainAccess, $fullName, $startDate);
        }

        return $all;
    }

    /** `Sim` is true; every other value, such as `Não`, is false (DEC-110). */
    private static function info(
        string $ispb,
        string $shortName,
        ?string $code,
        string $compe,
        string $mainAccess,
        string $fullName,
        string $startDate,
    ): BankInfo {
        return new BankInfo($ispb, $shortName, $code, $compe === 'Sim', $mainAccess, $fullName, $startDate);
    }
}
