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

    /** The accented letters that fold, by base letter (C-NORM-10). */
    private const ACCENTS = [
        'a' => 'áàâãäÁÀÂÃÄ',
        'c' => 'çÇ',
        'e' => 'éêÉÊ',
        'i' => 'íÍ',
        'o' => 'óôõÓÔÕ',
        'u' => 'úüÚÜ',
    ];

    /**
     * The municipality of a seven-digit IBGE code, or null when there is none (C-NULL-1).
     */
    public static function getByCode(string $code): ?MunicipalityInfo
    {
        $s = Normalise::canonical($code, '', self::CODE);
        if ($s === null) {
            return null;
        }
        foreach (MunicipalityData::MUNICIPALITIES as [$known, $name, $uf]) {
            if ($known === $s) {
                return new MunicipalityInfo($known, $name, $uf);
            }
        }

        return null;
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
        $accents = self::accents();
        $key = self::fold($wanted, $accents);
        foreach (MunicipalityData::MUNICIPALITIES as [$code, $known, $rowUf]) {
            if ($rowUf === $state && self::fold($known, $accents) === $key) {
                return $code;
            }
        }

        return null;
    }

    /**
     * The form two names compare in: one space between words, no accents, ASCII lower case (municipality.R3).
     *
     * @param array<string, string> $accents
     */
    private static function fold(string $name, array $accents): string
    {
        return \strtr(\strtolower(Normalise::collapse($name)), $accents);
    }

    /**
     * Each accented letter, as the base letter it folds to.
     *
     * @return array<string, string>
     */
    private static function accents(): array
    {
        $map = [];
        foreach (self::ACCENTS as $base => $letters) {
            foreach (\mb_str_split($letters) as $letter) {
                $map[$letter] = $base;
            }
        }

        return $map;
    }
}
