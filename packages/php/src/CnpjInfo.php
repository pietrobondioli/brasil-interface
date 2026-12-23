<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Cnpj::getInfo(). */
final readonly class CnpjInfo
{
    public function __construct(
        public string $root,
        public string $branch,
        public string $checkDigits,
    ) {}
}
