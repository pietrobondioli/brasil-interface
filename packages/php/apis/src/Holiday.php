<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** A national holiday (brasilApi.holidays, R9). */
final readonly class Holiday
{
    public function __construct(
        /** ISO date, `YYYY-MM-DD`. */
        public string $date,
        public string $name,
        /** For example `national`. */
        public string $category,
    ) {}
}
