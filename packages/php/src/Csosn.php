<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Normalise;

/**
 * CSOSN, the tax situation code of a Simples Nacional item: the 10 codes of Annex III-A (csosn.R3).
 * Only the ends are trimmed (csosn.R2). The CRT is not checked (csosn.R4, a use rule).
 */
final class Csosn
{
    private const PATTERN = '/\A(?:101|102|103|201|202|203|300|400|500|900)\z/';

    /** Whether the value is one of the 10 CSOSN codes (csosn.R5). Never raises because of the value (C-SIG-1). */
    public static function isValid(string $value): bool
    {
        return Normalise::canonical($value, '', self::PATTERN) !== null;
    }
}
