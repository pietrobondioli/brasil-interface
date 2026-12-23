<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\Generated\Registry;
use PHPUnit\Framework\TestCase;

final class RegistryTest extends TestCase
{
    public function testAnotherTypeForATextArgumentIsATypeErrorBeforeAnyRequest(): void
    {
        $this->expectException(\TypeError::class);
        Registry::call('ibge.listMunicipalities', [42], []);
    }

    public function testAnUnknownFunctionIsALogicExceptionForItsOptions(): void
    {
        $this->expectException(\LogicException::class);
        Registry::options('no.such');
    }
}
