<?php

declare(strict_types=1);

namespace BrasilInterface\Tests;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;
use BrasilInterface\Internal\Normalise;
use PHPUnit\Framework\Attributes\RunInSeparateProcess;
use PHPUnit\Framework\TestCase;

final class NormaliseTest extends TestCase
{
    public function testTrimsOnlyUnicodeWhiteSpace(): void
    {
        self::assertSame('1', Normalise::canonical("\u{a0}1\u{2028}", '', '/\A1\z/'));
        self::assertNull(Normalise::canonical("\u{feff}1", '', '/\A1\z/'));
    }

    public function testRejectsInvalidUtf8(): void
    {
        self::assertNull(Normalise::canonical("\xff1", '', '/.+/'));
    }

    public function testRemovesSeparatorsAndFoldsCaseOnlyWhenAsked(): void
    {
        self::assertSame('AB12', Normalise::canonical(' ab-1 2', ' -', '/\AAB12\z/', upper: true));
        self::assertNull(Normalise::canonical('ab12', '', '/\AAB12\z/'));
    }

    public function testCanonicalOrThrowNamesTheFunctionOnAWrongShape(): void
    {
        self::assertSame('1', Normalise::canonicalOrThrow('x.y', '1', '', '/\A1\z/', 'x.R1'));
        try {
            Normalise::canonicalOrThrow('x.y', '1', '', '/\A2\z/', 'x.R1');
            self::fail('expected invalid_input');
        } catch (BrasilInterfaceException $e) {
            self::assertSame(ErrorKind::InvalidInput, $e->kind);
            self::assertSame('x.y', $e->function);
        }
    }

    public function testFailedCheckFoldsCaseOnlyWhenAsked(): void
    {
        self::assertSame('shape', Normalise::failedCheck('ab', '', 'a-z', 2));
        self::assertSame('letter', Normalise::failedCheck('ab', '', 'A-Z', 2));
        self::assertSame('shape', Normalise::failedCheck('ab', '', 'A-Z', 2, true));
    }

    public function testCanonicalOrThrowDoesNotFoldCaseByDefault(): void
    {
        self::assertSame('ab', Normalise::canonicalOrThrow('x.y', 'ab', '', '/\A[a-z]{2}\z/', 'x.R1'));
    }

    public function testCountsCodePointsNotBytes(): void
    {
        $at_cap = str_repeat('é', 256); // 512 bytes, 256 code points
        self::assertSame($at_cap, Normalise::canonical($at_cap, '', '/\A.+\z/u'));
        self::assertNull(Normalise::canonical($at_cap . 'é', '', '/\A.+\z/u'));
    }

    /** Every kind of input against a matching and a non-matching shape, with and without case folding. */
    public function testEveryKindOfInputAgainstEveryShape(): void
    {
        $inputs = ['ab12', "\xff", str_repeat('a', 257), '', " \u{a0}ab12\u{2028}", "\u{feff}ab12"];
        foreach ($inputs as $value) {
            foreach (['/\\A[A-Z]+[0-9]+\\z/', '/\\A0+\\z/'] as $pattern) {
                foreach ([false, true] as $upper) {
                    Normalise::canonical($value, '', $pattern, $upper);
                }
            }
        }
        self::assertSame('AB12', Normalise::canonical(' ab12 ', ' ', '/\\AAB12\\z/', upper: true));
        self::assertNull(Normalise::canonical(' ab12 ', ' ', '/\\AAB12\\z/'));
        self::assertNull(Normalise::canonical(str_repeat('a', 257), '', '/\\Aa+\\z/'));
    }

    public function testTrimmedIsEmptyForAnyValueThatIsNotValidUtf8(): void
    {
        self::assertSame('a', Normalise::trimmed("\u{3000}a\u{2028}"));
        self::assertSame('', Normalise::trimmed("\xff"));
    }

    public function testTrimAndCollapseKeepTheValueSpacesOnly(): void
    {
        self::assertSame('a b', Normalise::collapse("  a \u{3000}\t b  "));
        self::assertSame('a', Normalise::trim("\u{2028}a\u{202f}"));
        self::assertNull(Normalise::bounded(str_repeat('a', 257)));
    }

    public function testWrongShapesAreNull(): void
    {
        self::assertNull(Normalise::canonical('abc', '', '/\\Ax\\z/'));
        self::assertSame('ABC', Normalise::canonical('abc', '', '/\\AABC\\z/', upper: true));
    }

    /**
     * A PCRE limit is not bad input: it surfaces as a LogicException, never as a null that looks like invalid input.
     * The pattern is compiled once per process with the limit in force, so this runs in its own process.
     */
    #[RunInSeparateProcess]
    public function testPcreFailureSurfacesAsALogicException(): void
    {
        // 10 lets the UTF-8 check pass and the trim run out (checked on PCRE2 in nixpkgs).
        ini_set('pcre.backtrack_limit', '10');
        $this->expectException(\LogicException::class);
        Normalise::canonical(str_repeat(' ', 200) . 'a' . str_repeat(' ', 50) . 'b', '', '/\A.+\z/u');
    }
}
