<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Nbs::get(): the nine-digit code and the title printed on its row (nbs.R3). */
final readonly class NbsInfo
{
    public function __construct(
        public string $code,
        public string $title,
    ) {}
}
