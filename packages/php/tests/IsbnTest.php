<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Isbn;
use BrasilInterface\IsbnInfo;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class IsbnTest extends TestCase
{
    /** @return iterable<string, array{string}> */
    public static function validIsbns(): iterable
    {
        yield '978 with hyphens' => ['978-92-95055-12-4'];
        yield '978' => ['9780306406157'];
        yield '979' => ['9791032305690'];
        yield 'check digit zero' => ['9780000000040'];
    }

    #[DataProvider('validIsbns')]
    public function testAcceptsAnIsbn13WithA978Or979PrefixAndTheRightCheckDigit(string $value): void
    {
        self::assertTrue(Isbn::isValid($value));
    }

    public function testRejectsAWrongCheckDigit(): void
    {
        self::assertFalse(Isbn::isValid('9780306406158'));
        self::assertFalse(Isbn::isValid('9780000000041'));
    }

    /** @return iterable<string, array{string}> */
    public static function otherPrefixes(): iterable
    {
        yield 'prefix 977' => ['9770306406157'];
        yield 'prefix 123' => ['1234567890123'];
    }

    #[DataProvider('otherPrefixes')]
    public function testRejectsAnyPrefixOtherThan978Or979(string $value): void
    {
        self::assertFalse(Isbn::isValid($value));
    }

    /** @return iterable<string, array{string}> */
    public static function wrongLengths(): iterable
    {
        yield 'ISBN-10' => ['0306406152'];
        yield 'ISBN-10 with X' => ['030640615X'];
        yield '12 digits' => ['978030640615'];
        yield '14 digits' => ['97803064061577'];
        yield 'empty' => [''];
    }

    #[DataProvider('wrongLengths')]
    public function testRejectsIsbn10AndAnyLengthOtherThan13(string $value): void
    {
        self::assertFalse(Isbn::isValid($value));
    }

    public function testHyphensAndSpacesGoAnywhereAndOtherCharactersDoNot(): void
    {
        self::assertTrue(Isbn::isValid('978-0-306-40615-7'));
        self::assertTrue(Isbn::isValid('978 0306406157'));
        self::assertTrue(Isbn::isValid("9780306406157 \t"));
        self::assertFalse(Isbn::isValid('978.0306406157'));
        self::assertFalse(Isbn::isValid('９７８０３０６４０６１５７'));
    }

    public function testBlankAndOverTheCapAreFalse(): void
    {
        self::assertFalse(Isbn::isValid('   '));
        self::assertFalse(Isbn::isValid(str_repeat('9', 257)));
    }

    public function testFormatGivesThe13DigitsCheckingThePrefixButNotTheDigit(): void
    {
        self::assertSame('9789295055124', Isbn::format('978-92-95055-12-4'));
        self::assertSame('9780306406157', Isbn::format('978-0-306-40615-7'));
        self::assertSame('9780306406158', Isbn::format('9780306406158'));
    }

    public function testParseGivesThe13DigitsCheckingThePrefixButNotTheDigit(): void
    {
        self::assertSame('9789295055124', Isbn::parse('978 92 95055 12 4'));
        self::assertSame('9789295055124', Isbn::parse('978-92-95055-12-4'));
    }

    public function testFormatAndParseRaiseIsbnR3ForAPrefixOtherThan978Or979(): void
    {
        foreach (['isbn.format' => fn() => Isbn::format('9770306406157'), 'isbn.parse' => fn() => Isbn::parse('9770306406157')] as $fn => $call) {
            try {
                $call();
                self::fail("{$fn} must raise");
            } catch (BrasilInterfaceException $e) {
                self::assertSame(ErrorKind::InvalidInput, $e->kind);
                self::assertSame($fn, $e->function);
                self::assertSame('isbn.R3', $e->rule);
            }
        }
    }

    /** @return iterable<string, array{string}> */
    public static function otherCharacters(): iterable
    {
        yield 'ISBN-10 with X' => ['030640615X'];
        yield 'letter in place of a digit' => ['97803064061X7'];
    }

    #[DataProvider('otherCharacters')]
    public function testFormatAndParseRaiseIsbnR2ForACharacterThatIsNotADigit(string $value): void
    {
        foreach (['isbn.format' => fn() => Isbn::format($value), 'isbn.parse' => fn() => Isbn::parse($value)] as $fn => $call) {
            try {
                $call();
                self::fail("{$fn} must raise");
            } catch (BrasilInterfaceException $e) {
                self::assertSame(ErrorKind::InvalidInput, $e->kind);
                self::assertSame($fn, $e->function);
                self::assertSame('isbn.R2', $e->rule);
            }
        }
    }

    /** @return iterable<string, array{string}> */
    public static function wrongShapes(): iterable
    {
        yield 'ISBN-10' => ['0306406152'];
        yield 'empty' => [''];
    }

    #[DataProvider('wrongShapes')]
    public function testFormatAndParseRaiseInvalidInputNamingIsbnR1(string $value): void
    {
        foreach (['isbn.format' => fn() => Isbn::format($value), 'isbn.parse' => fn() => Isbn::parse($value)] as $fn => $call) {
            try {
                $call();
                self::fail("{$fn} must raise");
            } catch (BrasilInterfaceException $e) {
                self::assertSame(ErrorKind::InvalidInput, $e->kind);
                self::assertSame($fn, $e->function);
                self::assertSame('isbn.R1', $e->rule);
            }
        }
    }

    public function testGetInfoGivesTheCanonicalFormPrefixAndCheckDigit(): void
    {
        self::assertEquals(new IsbnInfo('9780306406157', '978', '7'), Isbn::getInfo('9780306406157'));
        self::assertEquals(new IsbnInfo('9791032305690', '979', '0'), Isbn::getInfo('9791032305690'));
        self::assertEquals(new IsbnInfo('9789295055124', '978', '4'), Isbn::getInfo('978-92-95055-12-4'));
        self::assertSame('0', Isbn::getInfo('9780000000040')->checkDigit);
    }

    public function testGetInfoRaisesInvalidInputForAWrongPrefix(): void
    {
        try {
            Isbn::getInfo('9770306406157');
            self::fail('getInfo must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame('isbn.getInfo', $e->function);
            self::assertSame('isbn.R3', $e->rule);
        }
    }

    public function testGetInfoRaisesInvalidCheckDigitForAWrongDigit(): void
    {
        try {
            Isbn::getInfo('9780306406158');
            self::fail('getInfo must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidCheckDigit, $e->kind);
            self::assertSame('isbn.getInfo', $e->function);
            self::assertSame('isbn.R4', $e->rule);
        }
    }

    public function testGetInfoRaisesInvalidInputForAnEmptyValue(): void
    {
        try {
            Isbn::getInfo('');
            self::fail('getInfo must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame('isbn.R1', $e->rule);
        }
    }
}
