<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of ClassTrib::get(). */
final readonly class ClassTribInfo
{
    public function __construct(
        public string $code,
        public string $description,
        public string $cst,
    ) {}
}
