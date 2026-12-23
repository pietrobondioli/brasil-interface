<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/**
 * The provider of Cep::getAddressInfo (cep.R23, DEC-158). Its values are `viaCep` (the default) and `brasilApi`, so
 * another name cannot be written here: case cep.getAddressInfo.0006 is n/a for PHP (C-NAME-4, bad-option-value). The
 * registry still refuses another name, with invalid_argument, because Provider::tryFrom gives null for it.
 */
enum Provider: string
{
    case ViaCep = 'viaCep';
    case BrasilApi = 'brasilApi';
}
