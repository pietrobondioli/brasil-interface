<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\ServiceItem;
use BrasilInterface\ServiceItemInfo;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class ServiceItemTest extends TestCase
{
    public function testIsValidAcceptsTheSubitemsWithAWordingWithASpaceInsideAndAtTheEnds(): void
    {
        self::assertTrue(ServiceItem::isValid('1.01'));
        self::assertTrue(ServiceItem::isValid('40.01'));
        self::assertTrue(ServiceItem::isValid('1.03'));
        self::assertTrue(ServiceItem::isValid(' 1.02 '));
        self::assertTrue(ServiceItem::isValid('1. 02'));
    }

    /** @return iterable<string, array{string}> */
    public static function nonCodes(): iterable
    {
        yield 'a vetoed subitem' => ['3.01'];
        yield 'a leading zero' => ['01.01'];
        yield 'an item out of range' => ['41.01'];
        yield 'one digit after the dot' => ['1.1'];
        yield 'four digits after the dot' => ['1.0100'];
        yield 'a dash' => ['1-01'];
        yield 'a letter' => ['1.0a'];
        yield 'fullwidth digits' => ["\u{FF11}.\u{FF10}\u{FF11}"];
        yield 'a trailing dot' => ['1.01.'];
        yield 'an empty value' => [''];
    }

    #[DataProvider('nonCodes')]
    public function testIsValidRejectsAVetoedSubitemALeadingZeroAnItemOutOfRangeAndAWrongShape(string $value): void
    {
        self::assertFalse(ServiceItem::isValid($value));
        self::assertNull(ServiceItem::get($value));
    }

    public function testIsValidGivesFalseForATooLongValue(): void
    {
        self::assertFalse(ServiceItem::isValid('1.01' . str_repeat(' ', 253)));
    }

    public function testGetReturnsTheSubitemWithTheWordingInForce(): void
    {
        self::assertEquals(
            new ServiceItemInfo('1.01', 'Análise e desenvolvimento de sistemas.'),
            ServiceItem::get('1.01'),
        );
        self::assertSame('Programação.', ServiceItem::get(' 1.02 ')?->description);
        self::assertStringStartsWith('Processamento, armazenamento ou hospedagem', (string) ServiceItem::get('1.03')?->description);
    }
}
