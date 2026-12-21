<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of PixCode::getInfo(). A field the code does not have is null. */
final readonly class PixCodeInfo
{
    public function __construct(
        public ?string $pixKey,
        public ?string $url,
        public ?string $description,
        public ?string $amount,
        public string $txid,
        public string $merchantName,
        public string $merchantCity,
    ) {}
}
