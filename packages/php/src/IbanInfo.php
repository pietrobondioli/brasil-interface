<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Iban::getInfo(). */
final readonly class IbanInfo
{
    public function __construct(
        public string $ispb,
        public string $branch,
        public string $account,
        public string $accountType,
        public string $holder,
    ) {}
}
