<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of Cid10::get(). A flag is null when the source leaves it empty. */
final readonly class Cid10Info
{
    public function __construct(
        public string $code,
        public string $description,
        public ?string $classif,
        public ?string $restrSexo,
        public ?string $causaObito,
    ) {}
}
