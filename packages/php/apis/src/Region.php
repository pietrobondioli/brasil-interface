<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** One of the five regions of Brazil (ibge.listRegions). */
final readonly class Region
{
    public function __construct(
        public string $ibgeCode,
        public string $code,
        public string $name,
    ) {}
}
