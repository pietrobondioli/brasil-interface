<?php

declare(strict_types=1);

namespace BrasilInterface;

use BrasilInterface\Internal\Normalise;

/**
 * E-mail address, syntax only: the WHATWG "valid e-mail address" production (email.R1 to email.R12).
 * It does not check DNS or the mailbox.
 */
final class Email
{
    /**
     * The WHATWG expression, ASCII only: a local part, one `@`, and labels of 1 to 63 characters (email.R3, R4, R8).
     * The local part takes dots anywhere (email.R6). The `\/` is a literal slash in the class.
     */
    private const PATTERN = '/\A[a-zA-Z0-9.!#$%&\'*+\/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*\z/';

    /**
     * Whether the value is a valid e-mail address by syntax (email.R1 to email.R12).
     */
    public static function isValid(string $value): bool
    {
        return Normalise::canonical($value, '', self::PATTERN) !== null;
    }
}
