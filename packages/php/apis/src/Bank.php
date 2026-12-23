<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** A bank or payment institution, as BrasilAPI lists it (brasilApi.banks, R5). */
final readonly class Bank
{
    public function __construct(
        /** The ISPB, eight digits. */
        public string $ispb,
        public string $name,
        /** The COMPE code, or null for an institution that has none. */
        public ?int $code,
        public string $fullName,
    ) {}
}
