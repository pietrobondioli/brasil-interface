<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Internal\Random;
use BrasilInterface\Mode;
use BrasilInterface\VoterId;
use PHPUnit\Framework\Attributes\Group;
use PHPUnit\Framework\TestCase;

final class VoterIdTest extends TestCase
{
    public function testStrictModeIsStricterThanPermissive(): void
    {
        self::assertTrue(VoterId::isValid('100000010108', mode: Mode::Permissive));
        self::assertFalse(VoterId::isValid('100000010108', mode: Mode::Strict));
    }

    public function testAStrictModeNumberIsValid(): void
    {
        self::assertTrue(VoterId::isValid('102345670388', mode: Mode::Strict));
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

    /**
     * Every pair of check digits for several heads and both modes, against voterId.R5 to R7 written out here.
     * Skip-coverage: it runs without the driver; testOneValuePerRemainderAndCheckDigitCase is its covered form.
     */
    #[Group('skip-coverage')]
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

    /**
     * The sweep's rule with one value per UF group, remainder and check digit case: for each remainder of the first
     * check digit, every digit 0 to 9 of it; for each second-digit remainder, an accepted and a rejected digit.
     */
    public function testOneValuePerRemainderAndCheckDigitCase(): void
    {
        foreach ([1, 2, 28] as $uf) {
            $ufDigits = sprintf('%02d', $uf);
            for ($r1 = 0; $r1 <= 10; $r1++) {
                $sequence = self::sequence($r1);
                for ($dv1 = 0; $dv1 < 10; $dv1++) {
                    $r2 = self::weighted($ufDigits . $dv1, [7, 8, 9]) % 11;
                    foreach ([Mode::Permissive, Mode::Strict] as $mode) {
                        $accepted2 = self::accepted($r2, $uf, $mode);
                        $ok1 = in_array($dv1, self::accepted($r1, $uf, $mode), true);
                        // An accepted set is one or two digits and never both 8 and 9, so one of them is rejected.
                        $rejected = in_array(9, $accepted2, true) ? 8 : 9;
                        foreach ([...$accepted2, $rejected] as $dv2) {
                            $number = $sequence . $ufDigits . $dv1 . $dv2;
                            self::assertSame(
                                $ok1 && in_array($dv2, $accepted2, true),
                                VoterId::isValid($number, mode: $mode),
                                $number,
                            );
                        }
                    }
                }
            }
        }
    }

    public function testGenerateDrawsTheUfFromOneToTwentyEight(): void
    {
        $bounds = [];
        Random::$source = static function (int $min, int $max) use (&$bounds): int {
            $bounds[] = [$min, $max];

            return $min;
        };
        try {
            self::assertTrue(VoterId::isValid(VoterId::generate()));
        } finally {
            Random::$source = null;
        }
        self::assertContains([1, 28], $bounds);
    }

    public function testARemainderOfTenForDv1GivesZeroAndDv2FollowsIt(): void
    {
        // UF 01 is drawn first, then digits 5 0 0 0 0 0 0 0, which weigh 10 (mod 11) with weights 2 to 9: DV1 is 0, DV2 is 8.
        RandomScript::use([1, 5, 0, 0, 0, 0, 0, 0, 0]);
        try {
            self::assertSame('500000000108', VoterId::generate());
        } finally {
            RandomScript::reset();
        }
    }

    /** The first eight digits, counting up from zero, whose remainder for voterId.R5 is $remainder. */
    private static function sequence(int $remainder): string
    {
        for ($n = 0; ; $n++) {
            $digits = sprintf('%08d', $n);
            if (self::weighted($digits, [2, 3, 4, 5, 6, 7, 8, 9]) % 11 === $remainder) {
                return $digits;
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
     * @return non-empty-list<int>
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
