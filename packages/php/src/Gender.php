<?php

declare(strict_types=1);

namespace BrasilInterface;

/** The gender of the words in convertToWords: `masculine` (default) or `feminine` (number.R8). */
enum Gender: string
{
    case Masculine = 'masculine';
    case Feminine = 'feminine';
}
