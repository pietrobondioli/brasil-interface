<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** The closed set of error kinds of the clients (conventions C-ERR-2): network kinds plus the offline two. */
enum ApiErrorKind: string
{
    case Network = 'network';
    case Timeout = 'timeout';
    case NotFound = 'not_found';
    case RateLimited = 'rate_limited';
    case Auth = 'auth';
    case Upstream = 'upstream';
    case InvalidArgument = 'invalid_argument';
    case InvalidInput = 'invalid_input';
}
