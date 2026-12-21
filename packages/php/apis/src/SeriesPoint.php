<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** One point of a series: its ISO date and its value as the API writes it (bcbSgs.R5). */
final readonly class SeriesPoint
{
    public function __construct(
        public string $date,
        public string $value,
    ) {}
}
