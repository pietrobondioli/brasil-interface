<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\Generated\Registry;
use PHPUnit\Framework\TestCase;

final class RegistryTest extends TestCase
{
    public function testAnotherTypeForATextArgumentIsInvalidArgumentBeforeAnyRequest(): void
    {
        try {
            Registry::call('ibge.listMunicipalities', [42], []);
            self::fail('call must raise');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame(ApiErrorKind::InvalidArgument, $e->kind);
            self::assertSame('uf', $e->field);
            self::assertSame('C-NORM-9', $e->rule);
        }
    }

    public function testAnUnknownFunctionIsALogicExceptionForItsOptions(): void
    {
        $this->expectException(\LogicException::class);
        Registry::options('no.such');
    }
}
