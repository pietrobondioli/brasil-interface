<?php

declare(strict_types=1);

namespace BrasilInterface\Internal;

/**
 * The rule of each normalisation step a wrong value can break first, as in the Python `Steps`: `symbol` for a character
 * that is not an ASCII letter, digit or separator; `alphabet` for an ASCII letter or digit outside `$chars`; `length` for
 * a value that is not text, is over the cap, or has the wrong count (`$size`; without a size, every count is `length`).
 */
final readonly class Steps
{
    public function __construct(
        public string $symbol,
        public string $alphabet,
        public string $length,
        public ?int $size = null,
        public string $chars = '0-9',
    ) {}
}
