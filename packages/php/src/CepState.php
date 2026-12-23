<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Cep::getState(): the UF that owns the CEP's range (cep.R19). */
final readonly class CepState
{
    public function __construct(
        public string $uf,
    ) {}
}
