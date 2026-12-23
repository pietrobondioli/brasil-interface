<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of PixKey::getInfo(): `phone`, `email`, `cpf`, `cnpj` or `random`. */
final readonly class PixKeyInfo
{
    public function __construct(
        public string $type,
    ) {}
}
