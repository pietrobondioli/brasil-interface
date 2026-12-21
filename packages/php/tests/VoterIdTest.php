<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Mode;
use BrasilInterface\VoterId;
use PHPUnit\Framework\TestCase;

final class VoterIdTest extends TestCase
{
    public function testStrictModeIsStricterThanPermissive(): void
    {
        self::assertTrue(VoterId::isValid('100000010108', mode: Mode::Permissive));
        self::assertFalse(VoterId::isValid('100000010108', mode: Mode::Strict));
    }

    public function testModeAcceptsEnumOrString(): void
    {
        self::assertTrue(VoterId::isValid('102345670388', mode: 'strict'));
        self::assertTrue(VoterId::isValid('102345670388', mode: Mode::Strict));
    }

    public function testUnknownModeIsInvalidArgument(): void
    {
        try {
            VoterId::isValid('102345670388', mode: 'loose');
            self::fail('expected invalid_argument');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidArgument, $e->kind);
            self::assertSame('voterId.isValid', $e->function);
        }
    }

    public function testGenerateIsValidInStrictMode(): void
    {
        self::assertTrue(VoterId::isValid(VoterId::generate(), mode: Mode::Strict));
    }

    public function testGetInfoReturnsUf(): void
    {
        self::assertSame('RJ', VoterId::getInfo('102345670388')->uf);
    }

    public function testGetInfoRejectsUfOutsideRange(): void
    {
        try {
            VoterId::getInfo('123456789900');
            self::fail('expected invalid_input');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
        }
    }

    /** Every pair of check digits for several heads and both modes, against voterId.R5 to R7 written out here. */
    public function testEveryCheckDigitPairFollowsTheRemainderRules(): void
    {
        foreach ([1, 2, 28] as $uf) {
            for ($n = 0; $n < 12; $n++) {
                $head = sprintf('%08d%02d', $n * 1237, $uf);
                for ($dv1 = 0; $dv1 < 10; $dv1++) {
                    for ($dv2 = 0; $dv2 < 10; $dv2++) {
                        $number = $head . $dv1 . $dv2;
                        foreach ([Mode::Permissive, Mode::Strict] as $mode) {
                            $r1 = self::weighted(substr($number, 0, 8), [2, 3, 4, 5, 6, 7, 8, 9]) % 11;
                            $r2 = self::weighted(substr($number, 8, 3), [7, 8, 9]) % 11;
                            $want = in_array($dv1, self::accepted($r1, $uf, $mode), true)
                                && in_array($dv2, self::accepted($r2, $uf, $mode), true);
                            self::assertSame($want, VoterId::isValid($number, mode: $mode), $number);
                        }
                    }
                }
            }
        }
    }

    /** @param list<int> $weights */
    private static function weighted(string $digits, array $weights): int
    {
        $sum = 0;
        foreach ($weights as $i => $weight) {
            $sum += (int) $digits[$i] * $weight;
        }

        return $sum;
    }

    /**
     * voterId.R7: the digits accepted for a remainder.
     *
     * @return list<int>
     */
    private static function accepted(int $remainder, int $uf, Mode $mode): array
    {
        if ($remainder === 10) {
            return [0];
        }
        if ($remainder === 0 && ($uf === 1 || $uf === 2)) {
            return $mode === Mode::Strict ? [1] : [0, 1];
        }

        return [$remainder];
    }
}
