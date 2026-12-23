<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Isbn::getInfo(). */
final readonly class IsbnInfo
{
    public function __construct(
        public string $canonical,
        public string $prefix,
        public string $checkDigit,
    ) {}
}
