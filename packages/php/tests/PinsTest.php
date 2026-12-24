<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Generated\Pins;
use PHPUnit\Framework\TestCase;

final class PinsTest extends TestCase
{
    /** Every function the catalog ships in this package is pinned, and check() returns all of them. */
    public function testEveryPublicSignatureIsPinned(): void
    {
        self::assertCount(self::shipped('core'), Pins::check());
    }

    /** A pin that is not spread into the list would sit there as an array, not a closure. */
    public function testEveryPinIsAClosure(): void
    {
        foreach (Pins::check() as $pin) {
            self::assertInstanceOf(\Closure::class, $pin);
        }
    }

    /** The catalog functions of a package with status ship and doc written (spec/catalog/functions), as codegen picks them. */
    private static function shipped(string $package): int
    {
        $files = glob(dirname(__DIR__, 3) . '/spec/catalog/functions/*.json');
        self::assertNotEmpty($files);
        $count = 0;
        foreach ($files as $file) {
            $functions = json_decode((string) file_get_contents($file), true, 512, JSON_THROW_ON_ERROR);
            self::assertIsArray($functions);
            foreach ($functions as $f) {
                self::assertIsArray($f);
                $count += (int) (($f['status'] ?? null) === 'ship' && ($f['doc'] ?? null) === 'written' && ($f['package'] ?? null) === $package);
            }
        }

        return $count;
    }
}
