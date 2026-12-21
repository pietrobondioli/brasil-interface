<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** A municipality as IBGE gives it: its code, name and UF (ibge.R8). */
final readonly class Municipality
{
    public function __construct(
        public string $ibgeCode,
        public string $name,
        public string $uf,
    ) {}
}
