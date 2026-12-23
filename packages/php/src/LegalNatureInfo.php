<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of LegalNature::get(): a code of the table with its name and category (legalNature.R9, R10). */
final readonly class LegalNatureInfo
{
    public function __construct(
        public string $code,
        public string $description,
        public string $category,
    ) {}
}
