<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Internal\Digits;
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
}
