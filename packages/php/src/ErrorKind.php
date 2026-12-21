<?php

declare(strict_types=1);

namespace BrasilInterface;

/** The closed set of error kinds (conventions C-ERR-1). */
enum ErrorKind: string
{
    case InvalidInput = 'invalid_input';
    case InvalidCheckDigit = 'invalid_check_digit';
    case InvalidArgument = 'invalid_argument';
    case Unsupported = 'unsupported';
    case OutOfRange = 'out_of_range';
}
