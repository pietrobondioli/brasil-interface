<?php

declare(strict_types=1);

namespace BrasilInterface\Apis\Tests;

use BrasilInterface\Apis\ApiErrorKind;
use BrasilInterface\Apis\BrasilInterfaceApiException;
use BrasilInterface\Apis\Generated\Readers;
use BrasilInterface\Apis\Internal\NotText;
use PHPUnit\Framework\TestCase;

/** Each reader gives the value it was sent, or invalid_argument with its rule and field, for every kind of value. */
final class ReadersTest extends TestCase
{
    public function testArgTextGivesTextAndRefusesAnotherType(): void
    {
        self::assertSame('x', Readers::argText('value', 'x'));
        $this->expectException(NotText::class);
        $this->expectExceptionMessage('not representable: value is not a string in PHP');
        Readers::argText('value', 42);
    }

    public function testArgUfGivesTextAndNamesUfOtherwise(): void
    {
        self::assertSame('SP', Readers::argUf('f.g', 'SP', 'C-NORM-9'));
        $this->expectInvalidArgument('C-NORM-9', 'uf', fn() => Readers::argUf('f.g', 42, 'C-NORM-9'));
    }

    public function testTextDefaultsAndRefusesANonText(): void
    {
        self::assertSame('d', Readers::text('f.g', [], 'x', 'd'));
        self::assertSame('a', Readers::text('f.g', ['x' => 'a'], 'x', 'd'));
        $this->expectInvalidArgument('C-OPT-2', 'x', fn() => Readers::text('f.g', ['x' => 42], 'x', 'd'));
    }

    public function testOptionalTextAllowsNullAndRefusesANonText(): void
    {
        self::assertNull(Readers::optionalText('f.g', [], 'x', null));
        self::assertNull(Readers::optionalText('f.g', ['x' => null], 'x', 'd'));
        self::assertSame('a', Readers::optionalText('f.g', ['x' => 'a'], 'x', null));
        $this->expectInvalidArgument('C-OPT-2', 'x', fn() => Readers::optionalText('f.g', ['x' => 42], 'x', null));
    }

    public function testSecondsGivesANumberAndRefusesAnotherType(): void
    {
        self::assertSame(3, Readers::seconds('f.g', [], 'wait', 3));
        self::assertSame(5, Readers::seconds('f.g', ['wait' => 5], 'wait', 3));
        self::assertSame(1.5, Readers::seconds('f.g', ['wait' => 1.5], 'wait', 3));
        $this->expectInvalidArgument('C-OPT-2', 'wait', fn() => Readers::seconds('f.g', ['wait' => 'x'], 'wait', 3));
    }

    /** @param \Closure(): mixed $call */
    private function expectInvalidArgument(string $rule, string $field, \Closure $call): void
    {
        try {
            $call();
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceApiException $e) {
            self::assertSame(ApiErrorKind::InvalidArgument, $e->kind);
            self::assertSame($field, $e->field);
            self::assertSame($rule, $e->rule);
        }
    }
}
