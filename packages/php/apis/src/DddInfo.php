<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** The state and the cities of an area code, DDD (brasilApi.ddd, R7). */
final readonly class DddInfo
{
    /** @param list<string> $cities the city names, in the order of the reply */
    public function __construct(
        /** The UF, for example `SP`. */
        public string $state,
        public array $cities,
    ) {}
}
