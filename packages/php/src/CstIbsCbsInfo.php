<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of CstIbsCbs::get(). */
final readonly class CstIbsCbsInfo
{
    public function __construct(
        public string $code,
        public string $description,
    ) {}
}
