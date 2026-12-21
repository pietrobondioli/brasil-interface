<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Municipality::getByCode(). */
final readonly class MunicipalityInfo
{
    public function __construct(
        public string $code,
        public string $name,
        public string $uf,
    ) {}
}
