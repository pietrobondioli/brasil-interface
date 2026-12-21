<?php

declare(strict_types=1);

namespace BrasilInterface\Apis;

/** The one error type of this package (C-ERR-4). `function` is the spec id, e.g. `ibge.listStates`. */
final class BrasilInterfaceApiException extends \UnexpectedValueException
{
    /**
     * @param ?string $rule       the spec rule that failed; nothing fills it yet, so it is null (C-ERR-3)
     * @param ?string $field      on invalid_argument, the argument, option or record field that is wrong (C-ERR-3)
     * @param ?int    $retryAfter on rate_limited, the seconds the API asked to wait, when it said so
     */
    public function __construct(
        public readonly ApiErrorKind $kind,
        public readonly string $function,
        string $message,
        public readonly ?string $rule = null,
        public readonly ?string $field = null,
        public readonly ?int $retryAfter = null,
    ) {
        parent::__construct($message);
    }

    /** invalid_argument for a bad argument, option or record field. The field is required, so no call forgets it (C-ERR-3). */
    public static function badArgument(string $function, string $field, string $message): self
    {
        return new self(ApiErrorKind::InvalidArgument, $function, "{$function}: {$message}", field: $field);
    }
}
