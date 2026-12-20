<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Cnpj;
use PHPUnit\Framework\Attributes\CoversClass;
use PHPUnit\Framework\TestCase;

#[CoversClass(Cnpj::class)]
final class CnpjTest extends TestCase
{
    public function testAlphanumericFoldsAsciiCase(): void
    {
        self::assertTrue(Cnpj::isValid('12.abc.345/01de-35'));
        self::assertSame('12.ABC.345/01DE-35', Cnpj::format('12abc34501de35'));
    }

    public function testGenerateIsValid(): void
    {
        self::assertTrue(Cnpj::isValid(Cnpj::generate()));
    }
}
