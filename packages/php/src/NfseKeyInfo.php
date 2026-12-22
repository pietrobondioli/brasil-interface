<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of NfseKey::getInfo(). */
final readonly class NfseKeyInfo
{
    public function __construct(
        public string $municipalityCode,
        public string $environment,
        public string $federalIdKind,
        public string $federalId,
        public string $number,
        public string $yearMonth,
        public string $series,
        public string $randomCode,
        public string $checkDigit,
    ) {}
}
