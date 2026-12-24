<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Internal;

/** An argument that is not text, for a parameter PHP declares as a string (C-NORM-1). */
final class NotText extends \TypeError
{
    public function __construct(public readonly string $name)
    {
        parent::__construct("not representable: {$name} is not a string in PHP");
    }
}
