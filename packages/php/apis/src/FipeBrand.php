<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** A car brand of the FIPE table (brasilApi.fipe, R10). */
final readonly class FipeBrand
{
    public function __construct(
        /** The FIPE brand code, as text. */
        public string $code,
        public string $name,
    ) {}
}
