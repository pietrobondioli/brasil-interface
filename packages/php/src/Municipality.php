<?php

declare(strict_types=1);

namespace BrasilInterface;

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

    /**
     * The municipality of a seven-digit IBGE code, or null when there is none (C-NULL-1).
     */
    public static function getByCode(string $code): ?MunicipalityInfo
    {
        $s = Normalise::canonical($code, '', self::CODE);
        if ($s === null) {
            return null;
        }
        $row = MunicipalityData::MUNICIPALITIES[$s] ?? null;

        return $row === null ? null : new MunicipalityInfo($row[0], $row[1], $row[2]);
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
        foreach (MunicipalityData::CODES_BY_UF[$state] ?? [] as $code) {
            $known = MunicipalityData::MUNICIPALITIES[$code][1];
            if (Normalise::foldName($known, $accents) === $key) {
                return $code;
            }
        }

        return null;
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
        $codes = MunicipalityData::CODES_BY_DDD[$s] ?? null;
        if ($codes === null) {
            throw new BrasilInterfaceException(
                ErrorKind::InvalidInput,
                'municipality.listByAreaCode',
                'municipality.listByAreaCode: not one of the 67 DDDs',
                rule: 'municipality.R11',
            );
        }

        $found = [];
        foreach ($codes as $code) {
            $row = MunicipalityData::MUNICIPALITIES[$code];
            $found[] = new MunicipalityInfo($row[0], $row[1], $row[2]);
        }

        return $found;
    }
}
