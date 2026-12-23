<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\Certidao;
use BrasilInterface\CertidaoInfo;
use BrasilInterface\ErrorKind;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

final class CertidaoTest extends TestCase
{
    /** @return iterable<string, array{string, string}> */
    public static function formatInputs(): iterable
    {
        yield 'sixteen digits' => ['1234562000000188', '123456.2.0000001-88'];
        yield 'the mask' => ['123456.2.0000001-88', '123456.2.0000001-88'];
        yield 'book three' => ['123456.3.0000001-88', '123456.3.0000001-88'];
        yield 'padded with spaces' => [' 123456.2.0000001-88 ', '123456.2.0000001-88'];
    }

    #[DataProvider('formatInputs')]
    public function testFormatBuildsTheMaskedForm(string $value, string $expected): void
    {
        self::assertSame($expected, Certidao::format($value));
    }

    public function testParseReturnsTheSixteenDigits(): void
    {
        self::assertSame('1234562000000188', Certidao::parse('123456.2.0000001-88'));
        self::assertSame('1234562000000188', Certidao::parse('1234562000000188'));
    }

    public function testFormatAndParseDoNotCheckTheCheckDigits(): void
    {
        self::assertSame('123456.2.0000001-00', Certidao::format('123456.2.0000001-00'));
        self::assertSame('1234562000000100', Certidao::parse('123456.2.0000001-00'));
    }

    /** @return iterable<string, array{string}> */
    public static function wrongBooks(): iterable
    {
        yield 'book four, plain' => ['1234564000000188'];
        yield 'book four, masked' => ['123456.4.0000001-88'];
    }

    #[DataProvider('wrongBooks')]
    public function testTheBookMustBeTwoOrThree(string $value): void
    {
        $this->expectInvalidInput('certidao.format', 'certidao.R3', static fn() => Certidao::format($value));
        $this->expectInvalidInput('certidao.parse', 'certidao.R3', static fn() => Certidao::parse($value));
    }

    /** @return iterable<string, array{string, string}> */
    public static function badValues(): iterable
    {
        yield 'a separator where a digit belongs' => ['.23456.2.0000001-88', 'certidao.R2'];
        yield 'a dash in the dot place' => ['123456-2.0000001-88', 'certidao.R2'];
        yield 'a slash for the dash' => ['123456.2.0000001/88', 'certidao.R2'];
        yield 'an inner space' => ['123456 2.0000001-88', 'certidao.R2'];
        yield 'a letter in the mask' => ['A23456.2.0000001-88', 'certidao.R1'];
        yield 'an accented letter in the mask' => ["\u{e9}23456.2.0000001-88", 'certidao.R1'];
        yield 'fifteen digits' => ['123456220000018', 'certidao.R1'];
        yield 'seventeen digits' => ['12345620000001889', 'certidao.R1'];
        yield 'empty' => ['', 'certidao.R1'];
        yield 'too long' => [str_repeat('1', 257), 'certidao.R1'];
        yield 'not UTF-8' => ["\xFF", 'certidao.R1'];
    }

    #[DataProvider('badValues')]
    public function testFormatAndParseRaiseInvalidInputWithTheRuleOfTheFailedCheck(string $value, string $rule): void
    {
        $this->expectInvalidInput('certidao.format', $rule, static fn() => Certidao::format($value));
        $this->expectInvalidInput('certidao.parse', $rule, static fn() => Certidao::parse($value));
    }

    /** @param \Closure(): mixed $call */
    private function expectInvalidInput(string $fn, string $rule, \Closure $call): void
    {
        try {
            $call();
            self::fail("{$fn} must raise");
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame($fn, $e->function);
            self::assertSame($rule, $e->rule);
            self::assertNull($e->field);
        }
    }

    public function testGetInfoGivesTheFourFields(): void
    {
        $info = Certidao::getInfo('123456.2.0000001-88');
        self::assertInstanceOf(CertidaoInfo::class, $info);
        self::assertSame('123456', $info->cns);
        self::assertSame('2', $info->book);
        self::assertSame('0000001', $info->number);
        self::assertSame('88', $info->checkDigits);
    }

    public function testGetInfoAcceptsTheCheckDigitsNinetyEight(): void
    {
        self::assertSame('98', Certidao::getInfo('970000.2.0000042-98')->checkDigits);
    }

    public function testGetInfoRaisesInvalidCheckDigitForWrongDigits(): void
    {
        try {
            Certidao::getInfo('970000.2.0000042-01');
            self::fail('getInfo must raise');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidCheckDigit, $e->kind);
            self::assertSame('certidao.getInfo', $e->function);
            self::assertSame('certidao.R4', $e->rule);
        }
    }

    public function testGetInfoChecksTheShapeBeforeTheCheckDigits(): void
    {
        $this->expectInvalidInput('certidao.getInfo', 'certidao.R1', static fn() => Certidao::getInfo('97000020000042'));
    }
}
