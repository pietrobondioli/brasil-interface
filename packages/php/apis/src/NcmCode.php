<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** An NCM code of the Mercosur nomenclature, with its validity (brasilApi.ncm, R14). */
final readonly class NcmCode
{
    public function __construct(
        /** Eight digits, without the dots. */
        public string $code,
        /** As the service sends it, HTML markup included. */
        public string $description,
        /** ISO date. */
        public string $startDate,
        /** ISO date; `9999-12-31` when the code has no end. */
        public string $endDate,
    ) {}
}
