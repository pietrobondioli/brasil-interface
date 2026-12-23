<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** One day of a CPTEC forecast (brasilApi.cptec, R20). */
final readonly class CptecDay
{
    public function __construct(
        /** ISO date. */
        public string $date,
        public string $condition,
        public ?int $min,
        public ?int $max,
    ) {}
}
