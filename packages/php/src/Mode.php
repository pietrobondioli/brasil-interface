<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Strict or permissive check (conventions C-MODE-1). */
enum Mode: string
{
    case Permissive = 'permissive';
    case Strict = 'strict';

    /** The `mode` argument as a Mode; any other string is invalid_argument (C-OPT-2). */
    public static function of(string $fn, Mode|string $mode): self
    {
        if ($mode instanceof self) {
            return $mode;
        }

        return self::tryFrom($mode)
            ?? throw new BrasilInterfaceException(
                ErrorKind::InvalidArgument,
                $fn,
                "{$fn}: mode must be \"permissive\" or \"strict\"",
            );
    }
}
