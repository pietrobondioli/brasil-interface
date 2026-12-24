<?php

declare(strict_types=1);

namespace BrasilInterface;

/** The fields of a static Pix code for PixCode::build(). The three optional ones are null when absent. */
final readonly class PixCodeInput
{
    public function __construct(
        public ?string $pixKey,
        public ?string $merchantName,
        public ?string $merchantCity,
        public ?string $amount = null,
        public ?string $txid = null,
        public ?string $description = null,
    ) {}
}
