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

    /**
     * The DDD of the municipality with this seven-digit IBGE code, or null when the code is absent or malformed (C-NULL-1).
     */
    public static function getByMunicipalityCode(string $code): ?string
    {
        $s = Normalise::canonical($code, ' ', self::CODE);
        if ($s === null) {
            return null;
        }
        foreach (AreaCodeData::AREA_CODES as [$known, $ddd]) {
            if ($known === $s) {
                return $ddd;
            }
        }

        return null;
    }

    /**
     * The DDD with its UFs.
     *
     * @throws BrasilInterfaceException invalid_input with areaCode.R4 for a wrong shape, and with areaCode.R1 for a DDD that is not one of the 67
     */
    public static function getInfo(string $ddd): AreaCodeInfo
    {
        $s = Normalise::canonicalOrThrow('areaCode.getInfo', $ddd, ' ', self::DDD, 'areaCode.R4');
        $states = [];
        foreach (AreaCodeData::AREA_CODES as [, $known, $uf]) {
            if ($known === $s) {
                $states[] = $uf;
            }
        }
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
        $ddds = [];
        foreach (AreaCodeData::AREA_CODES as [, $ddd, $rowUf]) {
            if ($rowUf === $state) {
                $ddds[] = $ddd;
            }
        }
        $ddds = \array_values(\array_unique($ddds));
        \sort($ddds, \SORT_STRING);

        return $ddds;
    }
}
