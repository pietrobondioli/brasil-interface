<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\AreaCodeData;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Uf;

/**
 * DDD area codes: the DDD of a municipality, the UFs of a DDD and the DDDs of a UF (areaCode.R1 to R4).
 */
final class AreaCode
{
    private const CODE = '/\A[0-9]{7}\z/';
    private const DDD = '/\A[0-9]{2}\z/';

    /** @var array<array-key, string>|null the DDD of each municipality code, built on first use */
    private static ?array $dddByCode = null;
    /** @var array<array-key, list<string>>|null the UFs of each DDD, built on first use */
    private static ?array $ufsByDdd = null;
    /** @var array<array-key, list<string>>|null the DDDs of each UF, built on first use */
    private static ?array $dddsByUf = null;

    /**
     * The DDD of the municipality with this seven-digit IBGE code, or null when the code is absent or malformed (C-NULL-1).
     */
    public static function getByMunicipalityCode(string $code): ?string
    {
        $s = Normalise::canonical($code, ' ', self::CODE);
        if ($s === null) {
            return null;
        }
        self::$dddByCode ??= \array_column(AreaCodeData::AREA_CODES, 1, 0);

        return self::$dddByCode[$s] ?? null;
    }

    /**
     * The DDD with its UFs.
     *
     * @throws BrasilInterfaceException invalid_input with areaCode.R4 for a wrong shape, and with areaCode.R1 for a DDD that is not one of the 67
     */
    public static function getInfo(string $ddd): AreaCodeInfo
    {
        $s = Normalise::canonicalOrThrow('areaCode.getInfo', $ddd, ' ', self::DDD, 'areaCode.R4');
        self::$ufsByDdd ??= self::group(AreaCodeData::AREA_CODES, 1, 2);
        $states = self::$ufsByDdd[$s] ?? [];
        if ($states === []) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                'areaCode.getInfo',
                'areaCode.getInfo: not one of the 67 DDDs',
                rule: 'areaCode.R1',
            );
        }
        $states = \array_values(\array_unique($states));
        \sort($states, \SORT_STRING);

        return new AreaCodeInfo($s, $states);
    }

    /**
     * The DDDs with a current municipality in the UF, sorted.
     *
     * @return list<string>
     * @throws BrasilInterfaceException invalid_argument naming `uf` when it is not one of the 27 codes (C-NORM-9)
     */
    public static function listByState(string $uf): array
    {
        $state = Uf::of('areaCode.listByState', $uf);
        self::$dddsByUf ??= self::group(AreaCodeData::AREA_CODES, 2, 1);
        $ddds = \array_values(\array_unique(self::$dddsByUf[$state] ?? []));
        \sort($ddds, \SORT_STRING);

        return $ddds;
    }

    /**
     * The values of one column of every row, grouped by another column, in row order (the table is read once).
     *
     * @param list<list<string>> $rows
     * @return array<array-key, list<string>>
     */
    private static function group(array $rows, int $by, int $value): array
    {
        $groups = [];
        foreach ($rows as $row) {
            $groups[$row[$by]][] = $row[$value];
        }

        return $groups;
    }
}
