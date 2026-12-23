<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Cbo::get(), one occupation of the list. */
final readonly class CboInfo
{
    public function __construct(
        public string $code,
        public string $title,
    ) {}
}
