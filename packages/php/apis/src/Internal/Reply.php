<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Internal;

/** A reply: its status, its body, and the Retry-After header text when there was one. */
final readonly class Reply
{
    public function __construct(
        public int $status,
        public string $body,
        public ?string $retryAfter = null,
    ) {}
}
