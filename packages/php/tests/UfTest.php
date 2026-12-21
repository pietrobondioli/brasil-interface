<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Internal\Uf;
use PHPUnit\Framework\TestCase;

final class UfTest extends TestCase
{
    public function testFoldsCaseAndTrims(): void
    {
        self::assertSame('SP', Uf::of('x.y', 'sp'));
        self::assertSame('SP', Uf::of('x.y', " Sp\u{3000}"));
        self::assertSame('TO', Uf::of('x.y', 'TO'));
    }

    public function testRejectsNonStringsNonLettersAndUnknownCodes(): void
    {
        foreach ([42, null, 'S', 'S1', 'XX', "\u{17F}P", "\xff", 'SPA'] as $bad) {
            try {
                Uf::of('x.y', $bad);
                self::fail('expected invalid_argument');
            } catch (BrasilInterfaceException $e) {
                self::assertSame(ErrorKind::InvalidArgument, $e->kind);
                self::assertSame('x.y', $e->function);
                self::assertSame('uf', $e->field);
            }
        }
    }
}
