<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of NfeKey::getInfo(). */
final readonly class NfeKeyInfo
{
    public function __construct(
        public string $uf,
        public string $yearMonth,
        public string $issuer,
        public string $model,
        public string $series,
        public string $number,
        public string $emissionType,
        public string $numericCode,
        public string $checkDigit,
    ) {}
}
