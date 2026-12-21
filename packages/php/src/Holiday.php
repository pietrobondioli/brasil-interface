<?php

declare(strict_types=1);

namespace BrasilInterface;

/** One holiday of a year: its ISO date, its name and its scope, `BR` or a UF (date.R14). */
final readonly class Holiday
{
    public function __construct(
        public string $date,
        public string $name,
        public string $scope,
    ) {}
}
