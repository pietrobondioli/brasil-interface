<?php

declare(strict_types=1);

namespace BrasilInterface\Internal;

/** The random source of generate(). Tests replace `$source` to reach the retry branches. */
final class Random
{
    /** @var (\Closure(int, int): int)|null */
    public static ?\Closure $source = null;

    /** A uniform integer from $min to $max, both included. */
    public static function int(int $min, int $max): int
    {
        return (self::$source ?? \random_int(...))($min, $max);
    }
}
