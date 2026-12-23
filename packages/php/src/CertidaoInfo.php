<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Certidao::getInfo(): the four fields of a CNM (certidao.R8). */
final readonly class CertidaoInfo
{
    public function __construct(
        public string $cns,
        public string $book,
        public string $number,
        public string $checkDigits,
    ) {}
}
