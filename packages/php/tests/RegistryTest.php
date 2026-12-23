<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Generated\Registry;
use PHPUnit\Framework\TestCase;

final class RegistryTest extends TestCase
{
    public function testAnUnknownFunctionIsALogicExceptionForTheCall(): void
    {
        $this->expectException(\LogicException::class);
        Registry::call('no.such', [], []);
    }

    public function testAnUnknownFunctionIsALogicExceptionForItsOptions(): void
    {
        $this->expectException(\LogicException::class);
        Registry::options('no.such');
    }
}
