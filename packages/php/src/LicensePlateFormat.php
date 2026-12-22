<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Result of LicensePlate::getFormat(): `format` is `mercosul` or `legacy`. */
final readonly class LicensePlateFormat
{
    public function __construct(
        public string $format,
    ) {}
}
