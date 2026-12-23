<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of AreaCode::getInfo(): a DDD and its UFs, sorted, with no repeats (areaCode.R4). */
final readonly class AreaCodeInfo
{
    /** @param list<string> $states */
    public function __construct(
        public string $ddd,
        public array $states,
    ) {}
}
