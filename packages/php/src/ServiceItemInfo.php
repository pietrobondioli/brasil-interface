<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of ServiceItem::get(): the subitem code in the N.NN form and its wording in force (serviceItem.R3). */
final readonly class ServiceItemInfo
{
    public function __construct(
        public string $code,
        public string $description,
    ) {}
}
