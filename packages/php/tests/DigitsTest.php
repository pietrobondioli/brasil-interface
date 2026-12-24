<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Internal\Digits;
use BrasilInterface\Internal\Random;
use PHPUnit\Framework\TestCase;

final class DigitsTest extends TestCase
{
    public function testWeightsCycleFromTheRightEndingWithTwo(): void
    {
        self::assertSame([4, 3, 2], Digits::weightsFromRight(3));
        self::assertSame([9, 8, 7, 6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2], Digits::weightsFromRight(16));
    }

    public function testRandomDrawsTheRequestedNumberOfCharactersFromTheAlphabet(): void
    {
        for ($i = 0; $i < 200; $i++) {
            $out = Digits::random(12, Digits::DIGITS);
            self::assertMatchesRegularExpression('/\A[0-9]{12}\z/', $out);
        }
    }

    public function testTheFirstAndLastCharactersOfTheAlphabetCanBeDrawn(): void
    {
        try {
            Random::$source = static fn(int $min, int $max): int => $min;
            self::assertSame('XXX', Digits::random(3, 'XYZ'));
            Random::$source = static fn(int $min, int $max): int => $max;
            self::assertSame('ZZZ', Digits::random(3, 'XYZ'));
        } finally {
            RandomScript::reset();
        }
    }
}
