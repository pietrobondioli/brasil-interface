<?php

declare(strict_types=1);

namespace BrasilInterface;

/**
 * Result of Boleto::getInfo(). A bancario code fills the bank, currency and due date; an arrecadacao
 * code fills the segment, value type, reference and company. A field the type does not have is null.
 */
final readonly class BoletoInfo
{
    public function __construct(
        public string $type,
        public ?string $bankCode,
        public ?string $currency,
        public ?string $dueDate,
        public ?string $amount,
        public string $freeField,
        public ?string $segment,
        public ?string $valueType,
        public ?string $reference,
        public ?string $companyId,
    ) {}
}
