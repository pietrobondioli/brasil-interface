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

    /** Every domain registry is spread into both calls() and options(), so no domain drops out of either. */
    public function testEveryDomainRegistryIsSpreadIntoCallsAndOptions(): void
    {
        $files = glob(dirname(__DIR__) . '/src/Generated/*Registry.php');
        self::assertIsArray($files);
        $domains = array_diff(array_map(static fn(string $f): string => basename($f, '.php'), $files), ['Registry']);
        self::assertGreaterThan(50, count($domains));
        $calls = (new \ReflectionMethod(Registry::class, 'calls'))->invoke(null);
        self::assertIsArray($calls);
        foreach ($domains as $domain) {
            $domainCalls = (new \ReflectionMethod('BrasilInterface\\Generated\\' . $domain, 'calls'))->invoke(null);
            self::assertIsArray($domainCalls);
            foreach (array_keys($domainCalls) as $fn) {
                self::assertIsString($fn);
                self::assertArrayHasKey($fn, $calls, $fn);
                Registry::options($fn); // throws LogicException when the function's domain is missing from declared()
            }
        }
    }
}
