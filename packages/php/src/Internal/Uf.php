<?php

declare(strict_types=1);

namespace BrasilInterface\Internal;

use BrasilInterface\BrasilInterfaceException;

/** The UF argument and option (C-NORM-9): two ASCII letters, any case, one of the 27 codes. */
final class Uf
{
    private const CODES = [
        'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA',
        'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO',
    ];

    /** The canonical UF, or invalid_argument naming the function and the rule (C-NORM-9 unless a domain names its own). */
    public static function of(string $fn, string $value, string $rule = 'C-NORM-9'): string
    {
        $code = Normalise::trimmed($value);
        // The letters are checked before folding: strtoupper is ASCII only, so U+017F never folds to S.
        $uf = \strtoupper($code);
        if (\preg_match('/\A[A-Za-z]{2}\z/', $code) !== 1 || !\in_array($uf, self::CODES, true)) {
            throw BrasilInterfaceException::badArgument($fn, 'uf', $rule, 'uf is not one of the 27 codes');
        }

        return $uf;
    }
}
