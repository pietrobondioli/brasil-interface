<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Internal;

/**
 * Where and how one call sends its requests: the base URL without a final `/`, the timeout in ms,
 * the User-Agent (never empty), and the key that marks a number read as its text in this call (brasilApi.R18).
 */
final readonly class Client
{
    /** @param non-empty-string $userAgent */
    public function __construct(
        public string $fn,
        public string $baseUrl,
        public int $timeoutMs,
        public string $userAgent,
        public string $numberKey,
    ) {}
}
