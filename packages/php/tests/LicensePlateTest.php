<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\LicensePlate;
use BrasilInterface\LicensePlateFormat;
use BrasilInterface\PlateFormat;
use PHPUnit\Framework\TestCase;

final class LicensePlateTest extends TestCase
{
    protected function tearDown(): void
    {
        RandomScript::reset();
    }

    public function testFormatMasksTheOldFormatOnly(): void
    {
        self::assertSame('ABC-1234', LicensePlate::format('abc1234'));
        self::assertSame('ABC1D23', LicensePlate::format('ABC1D23'));
    }

    public function testFormatRaisesInvalidInputWithItsRule(): void
    {
        $this->assertRaisesWithRule(static fn() => LicensePlate::format('ABC123'), 'licensePlate.format', 'licensePlate.R1');
        $this->assertRaisesWithRule(static fn() => LicensePlate::format('ABC/1234'), 'licensePlate.format', 'licensePlate.R2');
        $this->assertRaisesWithRule(static fn() => LicensePlate::format('ABC1Ç23'), 'licensePlate.format', 'licensePlate.R3');
        $this->assertRaisesWithRule(static fn() => LicensePlate::format('ABC1DE3'), 'licensePlate.format', 'licensePlate.R4');
    }

    public function testGetFormatNamesTheFormat(): void
    {
        $mercosul = LicensePlate::getFormat('ABC1D23');
        self::assertInstanceOf(LicensePlateFormat::class, $mercosul);
        self::assertSame('mercosul', $mercosul->format);
        self::assertSame('legacy', LicensePlate::getFormat('ABC-1234')->format);
    }

    public function testGetFormatRaisesInvalidInputWithItsRule(): void
    {
        $this->assertRaisesWithRule(static fn() => LicensePlate::getFormat('AB1C234'), 'licensePlate.getFormat', 'licensePlate.R4');
    }

    public function testConvertMovesThePositionFiveDigitToALetter(): void
    {
        self::assertSame('ABC1C34', LicensePlate::convertToMercosul('ABC1234'));
        self::assertSame('ABC1A34', LicensePlate::convertToMercosul('ABC-1034'));
        self::assertSame('ABC1J34', LicensePlate::convertToMercosul('abc1934'));
    }

    public function testConvertLeavesAMercosulPlateAlone(): void
    {
        self::assertSame('ABC1D23', LicensePlate::convertToMercosul('abc1d23'));
    }

    public function testConvertRaisesInvalidInputWithItsRule(): void
    {
        $this->assertRaisesWithRule(static fn() => LicensePlate::convertToMercosul(''), 'licensePlate.convertToMercosul', 'licensePlate.R1');
    }

    public function testGenerateDrawsTheMercosulShapeByDefault(): void
    {
        RandomScript::use([0, 1, 2, 3, 4, 5, 6]);
        self::assertSame('ABC3E56', LicensePlate::generate());
    }

    public function testGenerateDrawsTheLegacyShapeAndMasksOnRequest(): void
    {
        RandomScript::use([25, 24, 23, 9, 8, 7, 6]);
        self::assertSame('ZYX-9876', LicensePlate::generate(formatted: true, plateFormat: PlateFormat::Legacy));
        RandomScript::use([25, 24, 23, 9, 8, 7, 6]);
        self::assertSame('ZYX9876', LicensePlate::generate(plateFormat: PlateFormat::Legacy));
    }

    public function testALowerCaseLetterInTheWrongShapeIsAShapeFault(): void
    {
        // Upper-cased, "abcd123" has the right length and characters but four letters in the first place: R4, not R3.
        $this->assertRaisesWithRule(static fn() => LicensePlate::parse('abcd123'), 'licensePlate.parse', 'licensePlate.R4');
    }

    public function testGenerateMercosulFormattedIsTheCanonicalForm(): void
    {
        RandomScript::use([0, 1, 2, 3, 4, 5, 6]);
        self::assertSame('ABC3E56', LicensePlate::generate(formatted: true));
    }

    public function testParseReturnsTheCanonicalPlateWithoutAMask(): void
    {
        self::assertSame('ABC1D23', LicensePlate::parse('abc-1d23'));
        self::assertSame('ABC1234', LicensePlate::parse('ABC 1234'));
        self::assertSame('ABC1D23', LicensePlate::parse(' ABC1D23 '));
    }

    public function testParseRaisesInvalidInputWithItsRule(): void
    {
        $this->assertRaisesWithRule(static fn() => LicensePlate::parse('ABC/1234'), 'licensePlate.parse', 'licensePlate.R2');
        $this->assertRaisesWithRule(static fn() => LicensePlate::parse('ABÇ!D23'), 'licensePlate.parse', 'licensePlate.R2');
        $this->assertRaisesWithRule(static fn() => LicensePlate::parse('ABC1Ç23'), 'licensePlate.parse', 'licensePlate.R3');
        $this->assertRaisesWithRule(static fn() => LicensePlate::parse('ABC123'), 'licensePlate.parse', 'licensePlate.R1');
        $this->assertRaisesWithRule(static fn() => LicensePlate::parse('ABC1DE3'), 'licensePlate.parse', 'licensePlate.R4');
    }

    /** @param callable(): mixed $call */
    private function assertRaisesWithRule(callable $call, string $function, string $rule): void
    {
        try {
            $call();
            self::fail("{$function} must raise");
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame($function, $e->function);
            self::assertSame($rule, $e->rule);
        }
    }
}
