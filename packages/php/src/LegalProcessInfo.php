<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of LegalProcess::getInfo(). Every field is text, leading zeros kept. */
final readonly class LegalProcessInfo
{
    public function __construct(
        public string $sequence,
        public string $checkDigits,
        public string $year,
        public string $branch,
        public string $court,
        public string $unit,
    ) {}
}
