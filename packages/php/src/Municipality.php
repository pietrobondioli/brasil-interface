<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\AreaCodeData;
use BrasilInterface\Generated\MunicipalityData;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Uf;

/**
 * Brazilian municipalities by IBGE code and by name (municipality.R1 to municipality.R8). Lookups never raise for their key.
 *
 * Text arguments are `mixed` on purpose: a value that is not a string is not valid, never a `\TypeError` (C-NORM-1).
 */
final class Municipality
{
    private const CODE = '/\A[0-9]{7}\z/';
    private const DDD = '/\A[0-9]{2}\z/';

    /** @var array<array-key, MunicipalityInfo>|null the record of each code, built on first use */
    private static ?array $rowsByCode = null;
    /** @var array<string, string>|null the code of each municipality by UF and folded name, the first row wins */
    private static ?array $codeByName = null;
    /** @var array<array-key, list<MunicipalityInfo>>|null the municipalities of each DDD, in code order */
    private static ?array $byAreaCode = null;

    /**
     * The municipality of a seven-digit IBGE code, or null when there is none (C-NULL-1).
     */
    public static function getByCode(string $code): ?MunicipalityInfo
    {
        $s = Normalise::canonical($code, '', self::CODE);
        if ($s === null) {
            return null;
        }
        return self::rowsByCode()[$s] ?? null;
    }

    /** @return array<array-key, MunicipalityInfo> */
    private static function rowsByCode(): array
    {
        if (self::$rowsByCode === null) {
            self::$rowsByCode = [];
            foreach (MunicipalityData::MUNICIPALITIES as [$code, $name, $uf]) {
                self::$rowsByCode[$code] = new MunicipalityInfo($code, $name, $uf);
            }
        }

        return self::$rowsByCode;
    }

    /**
     * The IBGE code of the municipality named in a UF, or null when there is none (C-NULL-1).
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes
     */
    public static function getCodeByName(string $name, string $uf): ?string
    {
        $state = Uf::of('municipality.getCodeByName', $uf);
        $wanted = Normalise::bounded($name);
        if ($wanted === null || $wanted === '') {
            return null;
        }
        $accents = Normalise::accents();
        $key = Normalise::foldName($wanted, $accents);
        if (self::$codeByName === null) {
            self::$codeByName = [];
            foreach (MunicipalityData::MUNICIPALITIES as [$code, $known, $rowUf]) {
                self::$codeByName[$rowUf . ' ' . Normalise::foldName($known, $accents)] ??= $code;
            }
        }

        return self::$codeByName[$state . ' ' . $key] ?? null;
    }

    /**
     * Every municipality, in code order (municipality.R10).
     *
     * @return list<MunicipalityInfo>
     */
    public static function list(): array
    {
        $everyone = [];
        foreach (MunicipalityData::MUNICIPALITIES as [$code, $name, $uf]) {
            $everyone[] = new MunicipalityInfo($code, $name, $uf);
        }

        return $everyone;
    }

    /**
     * The current municipalities of one DDD, in code order (municipality.R11).
     *
     * @return list<MunicipalityInfo>
     * @throws BrasilInterfaceException invalid_input with municipality.R11 for a wrong shape, and for a DDD that is not one of the 67
     */
    public static function listByAreaCode(string $ddd): array
    {
        $s = Normalise::canonicalOrThrow('municipality.listByAreaCode', $ddd, '', self::DDD, 'municipality.R11');
        self::$byAreaCode ??= self::groupByAreaCode();
        if (!isset(self::$byAreaCode[$s])) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                'municipality.listByAreaCode',
                'municipality.listByAreaCode: not one of the 67 DDDs',
                rule: 'municipality.R11',
            );
        }

        return self::$byAreaCode[$s];
    }

    /**
     * The municipalities of each DDD, in code order, from one pass over the table.
     *
     * @return array<array-key, list<MunicipalityInfo>>
     */
    private static function groupByAreaCode(): array
    {
        $dddByCode = \array_column(AreaCodeData::AREA_CODES, 1, 0);
        $groups = [];
        foreach (MunicipalityData::MUNICIPALITIES as [$code, $name, $uf]) {
            if (isset($dddByCode[$code])) {
                $groups[$dddByCode[$code]][] = new MunicipalityInfo($code, $name, $uf);
            }
        }

        return $groups;
    }
}
