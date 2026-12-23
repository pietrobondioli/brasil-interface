<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Cnae::get(). */
final readonly class CnaeInfo
{
    public function __construct(
        public string $code,
        public string $description,
    ) {}
}
