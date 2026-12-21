<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Internal\Random;

/** Replaces the random source with a fixed sequence, so a test picks the digits that generate() draws. */
final class RandomScript
{
    /** @param list<int> $values */
    public static function use(array $values): void
    {
        Random::$source = static function (int $min, int $max) use (&$values): int {
            $value = array_shift($values) ?? throw new \LogicException('the script ran out');
            if ($value < $min || $value > $max) {
                throw new \LogicException("scripted value {$value} is outside {$min}..{$max}");
            }

            return $value;
        };
    }

    public static function reset(): void
    {
        Random::$source = null;
    }
}
