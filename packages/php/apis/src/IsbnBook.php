<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** A book, by its ISBN-13 (brasilApi.isbn, R12). */
final readonly class IsbnBook
{
    /** @param list<string> $authors */
    public function __construct(
        public string $isbn,
        public string $title,
        public ?string $subtitle,
        public array $authors,
        public ?string $publisher,
        public ?int $year,
    ) {}
}
