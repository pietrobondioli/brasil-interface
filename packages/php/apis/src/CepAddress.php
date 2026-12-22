<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** A Brazilian address by CEP, with the fields both providers give (cep.R17, DEC-116). */
final readonly class CepAddress
{
    public function __construct(
        /** Eight digits, no hyphen. */
        public string $cep,
        public string $uf,
        public string $city,
        /** Empty text when the provider has none. */
        public string $neighborhood,
        /** Empty text when the provider has none. */
        public string $street,
    ) {}
}
