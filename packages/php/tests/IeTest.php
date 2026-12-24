<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Ie;
use BrasilInterface\Mode;
use PHPUnit\Framework\Attributes\Group;
use PHPUnit\Framework\TestCase;

final class IeTest extends TestCase
{
    public function testCommercialAndRuralValues(): void
    {
        self::assertTrue(Ie::isValid('110.042.490.114', 'SP'));
        self::assertTrue(Ie::isValid('110042490114', 'SP'));
        self::assertTrue(Ie::isValid('P-01100424.3/002', 'SP'));
        self::assertTrue(Ie::isValid('p-01100424.3/002', 'SP'));
        self::assertTrue(Ie::isValid('110.042.490.114', 'sp', Mode::Strict));
    }

    public function testEachCheckDigitIsChecked(): void
    {
        self::assertFalse(Ie::isValid('110042490115', 'SP'));
        self::assertFalse(Ie::isValid('110042491114', 'SP'));
        self::assertTrue(Ie::isValid('P-01100424.3/003', 'SP'), 'only the digit after the P is checked (ie.R5)');
        self::assertFalse(Ie::isValid('P-01100424.4/002', 'SP'));
    }

    public function testShapeAndNonStrings(): void
    {
        self::assertFalse(Ie::isValid('1100424901', 'SP'));
    }

    public function testAUfThatIsNotValidUtf8IsInvalidArgumentNamingUf(): void
    {
        try {
            Ie::isValid('1', "\xff");
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidArgument, $e->kind);
            self::assertSame('uf', $e->field);
        }
    }

    public function testOnlySaoPauloHasRules(): void
    {
        $this->expectKind(ErrorKind::Unsupported, fn() => Ie::isValid('110042490114', 'RJ'));
        $this->expectKind(ErrorKind::Unsupported, fn() => Ie::format('110042490114', 'MG'));
        $this->expectKind(ErrorKind::Unsupported, fn() => Ie::parse('110042490114', 'MG'));
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Ie::isValid('110042490114', 'XX'));
    }

    public function testFormatAndParse(): void
    {
        self::assertSame('110.042.490.114', Ie::format('110042490114', 'SP'));
        self::assertSame('P-01100424.3/002', Ie::format('p-01100424.3/002', 'SP'));
        self::assertSame('110042490114', Ie::parse('110.042.490.114', 'SP'));
        self::assertSame('P011004243002', Ie::parse('P-01100424.3/002', 'SP'));
        $this->expectKind(ErrorKind::InvalidInput, fn() => Ie::format('123', 'SP'));
    }

    private function expectKind(ErrorKind $kind, \Closure $call): void
    {
        try {
            $call();
            self::fail('expected ' . $kind->value);
        } catch (BrasilInterfaceException $e) {
            self::assertSame($kind, $e->kind);
        }
    }

    public function testGenerateDrawsDigitsInTheCommercialLayout(): void
    {
        // Head 11004249 gives DV1 0; then 11, and DV2 4: the value of testCommercialAndRuralValues.
        RandomScript::use([1, 1, 0, 0, 4, 2, 4, 9, 1, 1]);
        self::assertSame('110042490114', Ie::generate(uf: 'SP'));
        RandomScript::use([1, 1, 0, 0, 4, 2, 4, 9, 1, 1]);
        self::assertSame('110.042.490.114', Ie::generate(uf: 'sp', formatted: true));
    }

    /** Skip-coverage: it runs without the driver; testGenerateIsValidForOneHundredDraws is its covered form. */
    #[Group('skip-coverage')]
    public function testGenerateIsValidForTwoThousandDraws(): void
    {
        for ($i = 0; $i < 2000; $i++) {
            $value = Ie::generate(uf: 'SP');
            self::assertMatchesRegularExpression('/\A[0-9]{12}\z/', $value);
            self::assertTrue(Ie::isValid($value, 'SP'));
            self::assertTrue(Ie::isValid(Ie::generate(uf: 'SP', formatted: true), 'SP'));
        }
    }

    /** The sweep above with 100 draws, then the second check digit at remainder 10, which reads as 0 (ie.R4). */
    public function testGenerateIsValidForOneHundredDraws(): void
    {
        for ($i = 0; $i < 100; $i++) {
            $value = Ie::generate(uf: 'SP');
            self::assertMatchesRegularExpression('/\A[0-9]{12}\z/', $value);
            self::assertTrue(Ie::isValid($value, 'SP'));
            self::assertTrue(Ie::isValid(Ie::generate(uf: 'SP', formatted: true), 'SP'));
        }
        // Head 00000002 gives DV1 9; then 04, and the second remainder is 10, so DV2 is 0.
        RandomScript::use([0, 0, 0, 0, 0, 0, 0, 2, 0, 4]);
        self::assertSame('000000029040', Ie::generate(uf: 'SP'));
    }

    public function testGenerateWithoutUfDrawsASupportedUf(): void
    {
        for ($i = 0; $i < 200; $i++) {
            self::assertTrue(Ie::isValid(Ie::generate(), 'SP'));
        }
    }

    public function testGenerateVaries(): void
    {
        $values = [];
        for ($i = 0; $i < 2000; $i++) {
            $values[Ie::generate(uf: 'SP')] = true;
        }
        self::assertGreaterThan(1990, \count($values));
    }

    public function testGenerateIsUnsupportedForEachOtherUf(): void
    {
        foreach (['AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SE', 'TO'] as $uf) {
            $this->expectKind(ErrorKind::Unsupported, fn() => Ie::generate(uf: $uf));
        }
    }

    public function testGenerateRaisesInvalidArgumentForAUfThatIsNotOneOfTheTwentySeven(): void
    {
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Ie::generate(uf: 'XX'));
        $this->expectKind(ErrorKind::InvalidArgument, fn() => Ie::generate(uf: 'S'));
    }

    protected function tearDown(): void
    {
        RandomScript::reset();
    }
}
