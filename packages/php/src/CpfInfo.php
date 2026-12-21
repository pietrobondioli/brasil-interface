<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Cpf::getInfo(). */
final readonly class CpfInfo
{
    /** @param list<string> $states */
    public function __construct(
        public string $fiscalRegion,
        public array $states,
    ) {}
}
