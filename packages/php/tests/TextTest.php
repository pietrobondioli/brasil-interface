<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Text;
use PHPUnit\Framework\TestCase;

final class TextTest extends TestCase
{
    public function testCapitalizeUpperCasesOnlyTheFirstLetter(): void
    {
        self::assertSame('José da silva', Text::capitalize('josé da silva'));
        self::assertSame('Ação', Text::capitalize('ação'));
        self::assertSame('Ü', Text::capitalize('ü'));
        self::assertSame('', Text::capitalize(''));
    }

    public function testCapitalizeNeverUsesLocaleRulesAndDoesNotTrim(): void
    {
        self::assertSame("\u{131}sso", Text::capitalize("\u{131}sso"));
        self::assertSame("ßa", Text::capitalize("ßa"));
        self::assertSame('  abc', Text::capitalize('  abc'));
    }

    public function testRemoveAccentsFoldsTheTableLettersOnly(): void
    {
        self::assertSame('acao', Text::removeAccents('ação'));
        self::assertSame('CEIOU', Text::removeAccents('ÇÉÍÓÚ'));
        self::assertSame('AAAAEOOU', Text::removeAccents('ÀÂÃÄÊÔÕÜ'));
        self::assertSame("ñ ß \u{131}", Text::removeAccents("ñ ß \u{131}"));
    }

    public function testTheCapCountsCodePoints(): void
    {
        self::assertSame(256, \mb_strlen(Text::removeAccents(str_repeat('😀', 256)), 'UTF-8'));
        $this->expectRule(ErrorKind::InvalidInput, 'text.R5', fn() => Text::capitalize("\xff"));
        $this->expectRule(ErrorKind::InvalidInput, 'text.R5', fn() => Text::capitalize(str_repeat('😀', 257)));
    }

    public function testAnEncodedSurrogateIsNotText(): void
    {
        // C-NORM-1: the bytes of U+D800 are not UTF-8, so the value is invalid_input.
        $this->expectRule(ErrorKind::InvalidInput, 'text.R5', fn() => Text::capitalize("a\xed\xa0\x80"));
        $this->expectRule(ErrorKind::InvalidInput, 'text.R5', fn() => Text::removeAccents("\xed\xb0\x80"));
        self::assertSame("\u{1F600}", Text::capitalize("\u{1F600}"));
    }

    private function expectRule(ErrorKind $kind, string $rule, \Closure $call): void
    {
        try {
            $call();
            self::fail('expected ' . $kind->value);
        } catch (BrasilInterfaceException $e) {
            self::assertSame([$kind, $rule], [$e->kind, $e->rule]);
        }
    }
}
