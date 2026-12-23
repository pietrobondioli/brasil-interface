<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** Whether a `.br` domain is free to register (brasilApi.registroBrAvailability, R17). Not RDAP (DEC-66). */
final readonly class DomainAvailability
{
    public function __construct(
        /** The domain, lower case. */
        public string $domain,
        public bool $available,
    ) {}
}
