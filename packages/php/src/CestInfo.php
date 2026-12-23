<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Cest::get(). */
final readonly class CestInfo
{
    /** @param list<CestItem> $items the items in force of the code, in annex order (cest.R6) */
    public function __construct(
        public string $cest,
        public string $segment,
        public array $items,
    ) {}
}
