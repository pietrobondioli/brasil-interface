<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\MunicipalityData;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Uf;

/**
 * Brazilian municipalities by IBGE code and by name (municipality.R1 to municipality.R8). Lookups never raise for their key.
 *
 * Text arguments are `string`: under `strict_types`, a value that is not a string raises `\TypeError` before the function runs (C-NORM-1).
 */
final class Municipality
{
    private const CODE = '/\A[0-9]{7}\z/';
    private const DDD = '/\A[0-9]{2}\z/';

    /** @var array<string, array<string, string>> the code of each municipality of a UF by folded name, built per UF on first use */
    private static array $codesByName = [];

    /**
     * The municipality of a seven-digit IBGE code, or null when there is none (C-NULL-1).
     */
    public static function getByCode(string $code): ?MunicipalityInfo
    {
        $s = Normalise::canonical($code, ' ', self::CODE);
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
        self::$codesByName[$state] ??= self::codesByName($state, $accents);

        return self::$codesByName[$state][$key] ?? null;
    }

    /**
     * The code of each municipality of one UF by its folded name; the first row of a name wins.
     *
     * @param array<string, string> $accents from `Normalise::accents()`
     * @return array<string, string>
     */
    private static function codesByName(string $state, array $accents): array
    {
        $codes = [];
        foreach (MunicipalityData::CODES_BY_UF[$state] ?? [] as $code) {
            $codes[Normalise::foldName(MunicipalityData::MUNICIPALITIES[$code][1], $accents)] ??= $code;
        }

        return $codes;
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
        $s = Normalise::canonicalOrThrow('municipality.listByAreaCode', $ddd, ' ', self::DDD, 'municipality.R11');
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
