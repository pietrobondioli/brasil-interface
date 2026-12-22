<?php

declare(strict_types=1);

namespace BrasilInterface;

/** One participant of the STR, as Bank::getByCode, Bank::getByIspb and Bank::list return it (bank.R8). */
final readonly class BankInfo
{
    public function __construct(
        public string $ispb,
        public string $shortName,
        public ?string $code,
        public bool $participatesInCompe,
        public string $mainAccess,
        public string $fullName,
        public string $startDate,
    ) {}
}
