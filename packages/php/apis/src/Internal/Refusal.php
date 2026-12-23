<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Internal;

/** The field and the rule a 400 from the service is about: invalid_input with both named (brasilApi.R2). */
final readonly class Refusal
{
    public function __construct(
        public string $field,
        public string $rule,
    ) {}
}
