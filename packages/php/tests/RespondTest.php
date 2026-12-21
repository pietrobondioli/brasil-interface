<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\Internal\Respond;
use PHPUnit\Framework\TestCase;

final class RespondTest extends TestCase
{
    public function testDefaultsMissingArgsAndOptions(): void
    {
        self::assertSame(['returns' => true], Respond::line('{"fn":"cpf.isValid","args":["52998224725"]}'));
        $generated = Respond::line('{"fn":"cpf.generate"}');
        self::assertArrayHasKey('returns', $generated);
        self::assertIsString($generated['returns']);
    }

    public function testReportsAnUnknownFunctionAndAnyOtherFailureAsACrash(): void
    {
        self::assertSame(['crash' => 'LogicException: unknown function: nope.fn'], Respond::line('{"fn":"nope.fn"}'));
        $notJson = Respond::line('not json');
        self::assertArrayHasKey('crash', $notJson);
        self::assertIsString($notJson['crash']);
        self::assertStringStartsWith('JsonException:', $notJson['crash']);
    }

    public function testRejectsAMalformedRequest(): void
    {
        $malformed = ['crash' => 'LogicException: malformed request'];
        self::assertSame($malformed, Respond::line('"cpf.isValid"'));
        self::assertSame($malformed, Respond::line('[]'));
        self::assertSame($malformed, Respond::line('{"fn":"cpf.isValid","args":"52998224725"}'));
        self::assertSame($malformed, Respond::line('{"fn":"cpf.isValid","options":"strict"}'));
    }

    public function testAnOptionOfTheWrongTypeIsInvalidArgument(): void
    {
        self::assertSame(
            ['error' => ['kind' => 'invalid_argument', 'function' => 'cpf.format']],
            Respond::line('{"fn":"cpf.format","args":["52998224725"],"options":{"obfuscate":"yes"}}'),
        );
        self::assertSame(
            ['error' => ['kind' => 'invalid_argument', 'function' => 'voterId.isValid']],
            Respond::line('{"fn":"voterId.isValid","args":["102345670388"],"options":{"mode":true}}'),
        );
    }

    public function testBrasilInterfaceErrorsCarryOnlyKindAndFunction(): void
    {
        self::assertSame(
            ['error' => ['kind' => 'invalid_check_digit', 'function' => 'cpf.getInfo']],
            Respond::line('{"fn":"cpf.getInfo","args":["52998224726"]}'),
        );
    }
}
