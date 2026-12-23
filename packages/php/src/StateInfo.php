<?php

declare(strict_types=1);

namespace BrasilInterface;

/** One federative unit, as State::getByIbgeCode, State::list and State::listByRegion return it (state.R1 to state.R3). */
final readonly class StateInfo
{
    public function __construct(
        public string $ibgeCode,
        public string $uf,
        public string $name,
        public string $region,
    ) {}
}
