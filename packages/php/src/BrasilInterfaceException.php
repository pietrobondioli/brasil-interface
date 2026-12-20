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
    ) {
        parent::__construct($message);
    }
}
