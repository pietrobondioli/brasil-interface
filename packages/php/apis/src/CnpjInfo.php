<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** A company in the CNPJ register (brasilApi.cnpj, R4). */
final readonly class CnpjInfo
{
    public function __construct(
        public string $cnpj,
        public string $legalName,
        /** Empty text when the company has no trade name. */
        public string $tradeName,
        /** The registration status, for example `ATIVA`. */
        public string $status,
        /** ISO date, or null. */
        public ?string $openedOn,
        public string $city,
        public string $uf,
        /** The CEP, eight digits. */
        public string $zipCode,
    ) {}
}
