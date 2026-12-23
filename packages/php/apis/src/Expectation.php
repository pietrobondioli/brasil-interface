<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** One annual expectation of a Focus survey (bcbFocus.R3). Decimals are texts, as the BCB writes them. */
final readonly class Expectation
{
    public function __construct(
        public string $indicator,
        /** Null when the reply sends null. */
        public ?string $detail,
        /** ISO date of the survey. */
        public string $surveyDate,
        /** The year the expectation is for, as text. */
        public string $referenceYear,
        public string $mean,
        public string $median,
        public string $standardDeviation,
        /** Null when the reply sends null. */
        public ?string $min,
        /** Null when the reply sends null. */
        public ?string $max,
        /** Null when the reply sends null. */
        public ?int $respondents,
        public int $baseCount,
    ) {}
}
