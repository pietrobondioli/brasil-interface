<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of CstIbsCbs::get(). validUntil is null while the code is in force (DEC-245). */
final readonly class CstIbsCbsInfo
{
    public function __construct(
        public string $code,
        public string $description,
        public string $validFrom,
        public ?string $validUntil,
    ) {}
}
