<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Mode;
use PHPUnit\Framework\TestCase;

final class ModeTest extends TestCase
{
    public function testAModeOrItsName(): void
    {
        self::assertSame(Mode::Strict, Mode::of('x.y', Mode::Strict));
        self::assertSame(Mode::Permissive, Mode::of('x.y', 'permissive'));
    }

    public function testAnyOtherNameIsInvalidArgumentWithTheFunction(): void
    {
        try {
            Mode::of('x.y', 'loose');
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidArgument, $e->kind);
            self::assertSame('x.y', $e->function);
        }
    }
}
