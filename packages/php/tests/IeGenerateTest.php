<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Ie;
use PHPUnit\Framework\TestCase;

/** The draws of Ie::generate, apart from the 2000-draw test of IeGenerateValidityTest. */
final class IeGenerateTest extends TestCase
{
    public function testGenerateDrawsDigitsInTheCommercialLayout(): void
    {
        // Head 11004249 gives DV1 0; then 11, and DV2 4: the value of testCommercialAndRuralValues.
        RandomScript::use([1, 1, 0, 0, 4, 2, 4, 9, 1, 1]);
        self::assertSame('110042490114', Ie::generate(uf: 'SP'));
        RandomScript::use([1, 1, 0, 0, 4, 2, 4, 9, 1, 1]);
        self::assertSame('110.042.490.114', Ie::generate(uf: 'sp', formatted: true));
    }

    public function testGenerateWithoutUfDrawsASupportedUf(): void
    {
        for ($i = 0; $i < 200; $i++) {
            self::assertTrue(Ie::isValid(Ie::generate(), 'SP'));
        }
    }

    public function testGenerateVaries(): void
    {
        $values = [];
        for ($i = 0; $i < 2000; $i++) {
            $values[Ie::generate(uf: 'SP')] = true;
        }
        self::assertGreaterThan(1990, \count($values));
    }

    protected function tearDown(): void
    {
        RandomScript::reset();
    }
}
