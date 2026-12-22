<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** A reference rate or index (brasilApi.rates, R18). */
final readonly class Rate
{
    public function __construct(
        public string $name,
        /** The rate as a decimal string, for example `13.75` (DEC-109). */
        public string $value,
    ) {}
}
