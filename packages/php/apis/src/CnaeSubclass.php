<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** A CNAE subclass: its code, description, class code and observations (ibge.getCnae). */
final readonly class CnaeSubclass
{
    /** @param list<string> $observations */
    public function __construct(
        public string $code,
        public string $description,
        public string $classCode,
        public array $observations,
    ) {}
}
