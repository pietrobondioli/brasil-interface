<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** The closing PTAX rate of one currency on one day (bcbPtax.R4). `buy` and `sell` are decimal texts. */
final readonly class PtaxRate
{
    public function __construct(
        /** ISO date, the date asked for. */
        public string $date,
        /** Three upper-case letters. */
        public string $currency,
        /** cotacaoCompra, as a decimal text. */
        public string $buy,
        /** cotacaoVenda, as a decimal text. */
        public string $sell,
    ) {}
}
