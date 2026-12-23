<?php

declare(strict_types=1);

namespace BrasilInterface;

/** One item in force of a CEST code, as Cest::get() returns it. */
final readonly class CestItem
{
    /** @param list<string> $ncm the NCM entries as printed, in order (cest.R9) */
    public function __construct(
        public string $annex,
        public string $item,
        public array $ncm,
        public string $description,
    ) {}
}
