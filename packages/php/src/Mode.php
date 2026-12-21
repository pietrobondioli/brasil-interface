<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Strict or permissive check (conventions C-MODE-1). */
enum Mode: string
{
    case Permissive = 'permissive';
    case Strict = 'strict';
}
