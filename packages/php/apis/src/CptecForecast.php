<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** The forecast of a CPTEC city (brasilApi.cptec, R20). */
final readonly class CptecForecast
{
    /** @param list<CptecDay> $days the days, in the order of the reply */
    public function __construct(
        public string $city,
        public string $state,
        /** ISO date of the forecast. */
        public string $updatedOn,
        public array $days,
    ) {}
}
