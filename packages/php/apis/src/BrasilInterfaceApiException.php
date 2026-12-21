<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** The one error type of this package (C-ERR-4). `function` is the spec id, e.g. `ibge.listStates`. */
final class BrasilInterfaceApiException extends \UnexpectedValueException
{
    /** @param ?int $retryAfter on rate_limited, the seconds the API asked to wait, when it said so */
    public function __construct(
        public readonly ApiErrorKind $kind,
        public readonly string $function,
        string $message,
        public readonly ?int $retryAfter = null,
    ) {
        parent::__construct($message);
    }
}
