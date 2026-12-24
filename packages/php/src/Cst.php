<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Normalise;

/**
 * ICMS CST, the tax situation code of an item: an origin digit from Table A (0 to 8) and a Table B code in force.
 * Spaces are removed anywhere (cst.R2, C-NORM-3).
 */
final class Cst
{
    private const PATTERN = '/\A[0-8](?:00|02|10|15|20|30|40|41|50|51|53|60|61|70|90)\z/';

    /** Whether the value is an ICMS CST in force (cst.R5). Never raises because of the value (C-SIG-1). */
    public static function isValid(string $value): bool
    {
        return Normalise::canonical($value, ' ', self::PATTERN) !== null;
    }
}
