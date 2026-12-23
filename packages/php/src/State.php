<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Generated\StateData;
use BrasilInterface\Internal\Normalise;
use BrasilInterface\Internal\Uf;

/**
 * The 26 states and the Federal District, from a fixed table (state.R1 to state.R13). Lookups never raise for their key
 * (C-NULL-1). The lists are in IBGE code order.
 */
final class State
{
    private const IBGE_CODE = '/\A[0-9]{2}\z/';

    /** The state with this 2-digit IBGE code, or null when there is none (C-NULL-1). */
    public static function getByIbgeCode(string $code): ?StateInfo
    {
        $s = Normalise::canonical($code, '', self::IBGE_CODE);
        foreach (StateData::STATES as [$ibgeCode, $uf, $name, $region]) {
            if ($ibgeCode === $s) {
                return new StateInfo($ibgeCode, $uf, $name, $region);
            }
        }

        return null;
    }

    /** The name of the state with this 2-digit IBGE code, or null when there is none (C-NULL-1). */
    public static function getNameByCode(string $code): ?string
    {
        return self::getByIbgeCode($code)?->name;
    }

    /**
     * The 2-digit IBGE code of the state with this name, or null when there is none. Accents, case and repeated spaces
     * are ignored; a partial name does not match (state.R7).
     */
    public static function getCodeByName(string $name): ?string
    {
        $accents = Normalise::accents();
        $wanted = Normalise::foldName(Normalise::bounded($name) ?? '', $accents);
        foreach (StateData::STATES as [$code, , $known]) {
            if (Normalise::foldName($known, $accents) === $wanted) {
                return $code;
            }
        }

        return null;
    }

    /**
     * The UTC offset of the state, as `-HH:MM` (state.R8 to state.R12).
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes (state.R5)
     * @throws BrasilInterfaceException unsupported for AM, whose two zones have no municipality table (state.R11)
     */
    public static function getTimezone(string $uf): string
    {
        $code = Uf::of('state.getTimezone', $uf, 'state.R5');
        // Column 1 is the UF and column 4 the timezone of each row of StateData::STATES.
        $zone = \array_column(StateData::STATES, 4, 1)[$code];

        return $zone ?? throw new BrasilInterfaceException(
            ErrorKind::Unsupported,
            'state.getTimezone',
            "state.getTimezone: {$code} has two zones and no municipality table (DEC-118)",
            rule: 'state.R11',
        );
    }

    /**
     * The capital of the state, as a municipality name (state.R13). AM has one, though its timezone is unsupported.
     *
     * @throws BrasilInterfaceException invalid_argument when `uf` is not one of the 27 codes (state.R5)
     */
    public static function getCapital(string $uf): string
    {
        $code = Uf::of('state.getCapital', $uf, 'state.R5');
        // Column 1 is the UF and column 5 the capital of each row of StateData::STATES.
        return \array_column(StateData::STATES, 5, 1)[$code];
    }

    /**
     * The 27 states, in IBGE code order (state.R1 to state.R3).
     *
     * @return list<StateInfo>
     */
    public static function list(): array
    {
        return self::rows(null);
    }

    /**
     * The states of one region, in IBGE code order.
     *
     * @return list<StateInfo>
     *
     * @throws BrasilInterfaceException invalid_argument when `region` is not N, NE, SE, S or CO (state.R6)
     */
    public static function listByRegion(string $region): array
    {
        // The region codes are the keys of the generated StateData::REGIONS (state.R3), so none is typed here.
        // A region has no length cap (C-NORM-8 covers identifiers only): trim and fold, then look it up.
        $code = \strtoupper(Normalise::trimmed($region));
        if (!\array_key_exists($code, StateData::REGIONS)) {
            throw BrasilInterfaceException::badArgument('state.listByRegion', 'region', 'state.R6', 'region is not N, NE, SE, S or CO');
        }

        return self::rows($code);
    }

    /**
     * The five regions, in code order (state.R3).
     *
     * @return list<RegionInfo>
     */
    public static function getRegions(): array
    {
        $all = [];
        foreach (StateData::REGIONS as $code => $name) {
            $all[] = new RegionInfo($code, $name);
        }

        return $all;
    }

    /**
     * The rows of one region, or every row when `$region` is null.
     *
     * @return list<StateInfo>
     */
    private static function rows(?string $region): array
    {
        $all = [];
        foreach (StateData::STATES as [$ibgeCode, $uf, $name, $rowRegion]) {
            if ($region === null || $rowRegion === $region) {
                $all[] = new StateInfo($ibgeCode, $uf, $name, $rowRegion);
            }
        }

        return $all;
    }
}
