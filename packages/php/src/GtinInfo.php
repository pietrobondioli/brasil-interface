<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Gtin::getInfo(). */
final readonly class GtinInfo
{
    public function __construct(
        public string $type,
        public string $value,
        public string $checkDigit,
    ) {}
}
