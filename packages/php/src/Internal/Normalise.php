<?php

declare(strict_types=1);

namespace BrasilInterface\Internal;

use BrasilInterface\BrasilInterfaceException;
use BrasilInterface\ErrorKind;

/** Input normalisation (conventions C-NORM-2 to C-NORM-8), shared by every domain. */
final class Normalise
{
    private const MAX_CODE_POINTS = 256; // C-NORM-8

    // Unicode White_Space (C-NORM-2), listed on purpose: PHP trim() keeps U+00A0 and strips NUL.
    private const WHITE_SPACE = '\x{9}-\x{d}\x{20}\x{85}\x{a0}\x{1680}\x{2000}-\x{200a}\x{2028}\x{2029}\x{202f}\x{205f}\x{3000}';
    private const TRIM = '/\A[' . self::WHITE_SPACE . ']+|[' . self::WHITE_SPACE . ']+\z/u';

    /**
     * The canonical form, or null when the value is not a UTF-8 string, is longer than 256 code points,
     * or does not match the shape after the steps above. Throws LogicException only when PCRE itself fails
     * (a limit), so that a failure is never read as a wrong answer.
     *
     * @param string $separators characters removed anywhere (C-NORM-3)
     * @param string $pattern    the canonical shape, checked after folding (C-NORM-4, C-NORM-5)
     * @param bool   $upper      fold ASCII a-z to upper case first (C-NORM-5)
     */
    public static function canonical(mixed $value, string $separators, string $pattern, bool $upper = false): ?string
    {
        if (!is_string($value)) {
            return null;
        }
        if (\preg_match('//u', $value) !== 1) {
            return null;
        }
        if (mb_strlen($value, 'UTF-8') > self::MAX_CODE_POINTS) {
            return null;
        }
        $trimmed = \preg_replace(self::TRIM, '', $value)
            ?? throw new \LogicException('normalise: PCRE failed to trim a valid value (limit reached)');
        $bare = str_replace(str_split($separators), '', $trimmed);
        if ($upper) {
            $bare = strtoupper($bare); // ASCII only since PHP 8.2
        }

        return \preg_match($pattern, $bare) === 1 ? $bare : null;
    }

    /** `canonical`, or invalid_input naming the function. */
    public static function canonicalOrThrow(
        string $fn,
        mixed $value,
        string $separators,
        string $pattern,
        bool $upper = false,
    ): string {
        return self::canonical($value, $separators, $pattern, $upper)
            ?? throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value has the wrong shape");
    }
}
