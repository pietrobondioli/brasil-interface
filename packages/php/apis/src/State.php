<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** One of the 27 units of the federation, with its region (ibge.listStates). */
final readonly class State
{
    public function __construct(
        public string $ibgeCode,
        public string $uf,
        public string $name,
        public Region $region,
    ) {}
}
