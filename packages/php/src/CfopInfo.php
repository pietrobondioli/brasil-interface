<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Cfop::get(). */
final readonly class CfopInfo
{
    public function __construct(
        public string $code,
        public string $description,
        public string $direction,
        public string $destination,
    ) {}
}
