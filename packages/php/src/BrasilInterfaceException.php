<?php

declare(strict_types=1);

namespace BrasilInterface;

/** The one error type of this package (C-ERR-4). `function` is the spec id, e.g. `cpf.format`. */
final class BrasilInterfaceException extends \UnexpectedValueException
{
    public function __construct(
        public readonly ErrorKind $kind,
        public readonly string $function,
        string $message,
        /** The id of the spec rule that failed (C-ERR-3). */
        public readonly ?string $rule = null,
        /** On invalid_argument, the argument, option or record field that is wrong (C-ERR-3). */
        public readonly ?string $field = null,
    ) {
        parent::__construct($message);
    }

    /** invalid_argument for a bad argument, option or record field. The rule and the field are required, so no call forgets them (C-ERR-3, C-ERR-4). */
    public static function badArgument(string $function, string $field, string $rule, string $message): self
    {
        return new self(ErrorKind::InvalidArgument, $function, "{$function}: {$message}", rule: $rule, field: $field);
    }
}
