<?php

declare(strict_types=1);

namespace BrasilInterface;

/** The plate format generate() draws (licensePlate.R13): the Mercosul `LLLNLNN` (default) or the old `LLLNNNN`. */
enum PlateFormat: string
{
    case Mercosul = 'mercosul';
    case Legacy = 'legacy';
}
