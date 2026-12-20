<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of VoterId::getInfo(). */
final readonly class VoterIdInfo
{
    public function __construct(
        public string $uf,
    ) {}
}
