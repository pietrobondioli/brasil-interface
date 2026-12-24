<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Ie;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

/** The 2000 draws of Ie::generate that are valid, in 20 data sets of 100: the slowest test of the suite. */
final class IeGenerateValidityTest extends TestCase
{
    /** @return iterable<string, array{int}> */
    public static function batches(): iterable
    {
        for ($batch = 0; $batch < 20; $batch++) {
            yield "batch {$batch}" => [$batch];
        }
    }

    #[DataProvider('batches')]
    public function testGenerateIsValidForTwoThousandDraws(int $batch): void
    {
        for ($i = 0; $i < 100; $i++) {
            $value = Ie::generate(uf: 'SP');
            self::assertMatchesRegularExpression('/\A[0-9]{12}\z/', $value);
            self::assertTrue(Ie::isValid($value, 'SP'));
            self::assertTrue(Ie::isValid(Ie::generate(uf: 'SP', formatted: true), 'SP'));
        }
    }
}
