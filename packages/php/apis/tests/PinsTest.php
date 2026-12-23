<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\Generated\Pins;
use PHPUnit\Framework\TestCase;

final class PinsTest extends TestCase
{
    /** Every public function of the apis is pinned, and check() returns all of them. */
    public function testEveryPublicSignatureIsPinned(): void
    {
        self::assertCount(19, Pins::check());
    }
}
