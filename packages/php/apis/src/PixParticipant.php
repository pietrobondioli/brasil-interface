<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** An institution that takes part in Pix (brasilApi.pixParticipants, R15). */
final readonly class PixParticipant
{
    public function __construct(
        public string $ispb,
        public string $name,
        public string $shortName,
        public string $modality,
        public string $participationType,
        /** ISO date, or null. */
        public ?string $startedOn,
    ) {}
}
