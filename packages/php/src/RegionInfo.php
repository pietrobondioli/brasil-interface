<?php

declare(strict_types=1);

namespace BrasilInterface;

/** One region, as State::getRegions returns it (state.R3). */
final readonly class RegionInfo
{
    public function __construct(
        public string $code,
        public string $name,
    ) {}
}
