<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Generated\Readers;
use BrasilInterface\Internal\NotText;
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

    public function testFlagDefaultsAndRefusesANonBoolean(): void
    {
        self::assertFalse(Readers::flag('f.g', [], 'obfuscate', false));
        self::assertTrue(Readers::flag('f.g', ['obfuscate' => true], 'obfuscate', false));
        $this->expectInvalidArgument('C-OPT-2', 'obfuscate', fn() => Readers::flag('f.g', ['obfuscate' => 'yes'], 'obfuscate', false));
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

    public function testUfAllowsNullAndNamesUfWhenNotText(): void
    {
        self::assertNull(Readers::uf('f.g', [], 'uf', null));
        self::assertNull(Readers::uf('f.g', ['uf' => null], 'uf', 'SP'));
        self::assertSame('SP', Readers::uf('f.g', ['uf' => 'SP'], 'uf', null));
        $this->expectInvalidArgument('C-NORM-9', 'uf', fn() => Readers::uf('f.g', ['uf' => 42], 'uf', null));
    }

    public function testRequiredFieldGivesTextAndNamesTheRuleWhenMissingOrNotText(): void
    {
        self::assertSame('a', Readers::requiredField('f.g', ['k' => 'a'], 'k', 'r.R1'));
        $this->expectInvalidArgument('r.R1', 'k', fn() => Readers::requiredField('f.g', [], 'k', 'r.R1'));
        $this->expectInvalidArgument('r.R1', 'k', fn() => Readers::requiredField('f.g', ['k' => 42], 'k', 'r.R1'));
    }

    public function testOptionalFieldAllowsNullAndNamesTheRuleWhenNotText(): void
    {
        self::assertNull(Readers::optionalField('f.g', [], 'k', 'r.R1'));
        self::assertNull(Readers::optionalField('f.g', ['k' => null], 'k', 'r.R1'));
        self::assertSame('a', Readers::optionalField('f.g', ['k' => 'a'], 'k', 'r.R1'));
        $this->expectInvalidArgument('r.R1', 'k', fn() => Readers::optionalField('f.g', ['k' => 42], 'k', 'r.R1'));
    }

    /** @param \Closure(): mixed $call */
    private function expectInvalidArgument(string $rule, string $field, \Closure $call): void
    {
        try {
            $call();
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidArgument, $e->kind);
            self::assertSame($field, $e->field);
            self::assertSame($rule, $e->rule);
        }
    }
}
