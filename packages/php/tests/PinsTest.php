<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Generated\Pins;
use PHPUnit\Framework\TestCase;

final class PinsTest extends TestCase
{
    /** Every pin is a typed closure of a public method, and check() returns all of them. */
    public function testEveryPublicSignatureIsPinned(): void
    {
        self::assertCount(101, Pins::check());
    }
}
