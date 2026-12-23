<?php

declare(strict_types=1);

namespace BrasilInterface;

/** Text: the first letter in upper case, and no accents on Portuguese letters (text.R1 to R5). */
final class Text
{
    private const MAX_CODE_POINTS = 256; // C-NORM-8, counted as given (DEC-271)
    /** C-NORM-10: the letters of the table and their upper case. Nothing else changes case. */
    private const UPPER = [
        'a' => 'A', 'b' => 'B', 'c' => 'C', 'd' => 'D', 'e' => 'E', 'f' => 'F', 'g' => 'G', 'h' => 'H', 'i' => 'I',
        'j' => 'J', 'k' => 'K', 'l' => 'L', 'm' => 'M', 'n' => 'N', 'o' => 'O', 'p' => 'P', 'q' => 'Q', 'r' => 'R',
        's' => 'S', 't' => 'T', 'u' => 'U', 'v' => 'V', 'w' => 'W', 'x' => 'X', 'y' => 'Y', 'z' => 'Z',
        'á' => 'Á', 'à' => 'À', 'â' => 'Â', 'ã' => 'Ã', 'ä' => 'Ä', 'ç' => 'Ç', 'é' => 'É', 'ê' => 'Ê', 'í' => 'Í',
        'ó' => 'Ó', 'ô' => 'Ô', 'õ' => 'Õ', 'ú' => 'Ú', 'ü' => 'Ü',
    ];
    /** C-NORM-10: accents fold to the base letter, the same case. No Unicode normalisation (DEC-77). */
    private const BASE = [
        'á' => 'a', 'à' => 'a', 'â' => 'a', 'ã' => 'a', 'ä' => 'a', 'ç' => 'c', 'é' => 'e', 'ê' => 'e', 'í' => 'i',
        'ó' => 'o', 'ô' => 'o', 'õ' => 'o', 'ú' => 'u', 'ü' => 'u',
        'Á' => 'A', 'À' => 'A', 'Â' => 'A', 'Ã' => 'A', 'Ä' => 'A', 'Ç' => 'C', 'É' => 'E', 'Ê' => 'E', 'Í' => 'I',
        'Ó' => 'O', 'Ô' => 'O', 'Õ' => 'O', 'Ú' => 'U', 'Ü' => 'U',
    ];

    /**
     * The first letter in upper case, the rest unchanged: `josé da silva` is `José da silva`.
     *
     * @throws BrasilInterfaceException invalid_input for a value over 256 code points, or not UTF-8 text (text.R5)
     */
    public static function capitalize(string $value): string
    {
        $s = self::textOf('text.capitalize', $value);

        return \strtr(\mb_substr($s, 0, 1, 'UTF-8'), self::UPPER) . \mb_substr($s, 1, null, 'UTF-8');
    }

    /**
     * The value with the accents of Portuguese letters removed: `ação` is `acao`.
     *
     * @throws BrasilInterfaceException invalid_input for a value over 256 code points, or not UTF-8 text (text.R5)
     */
    public static function removeAccents(string $value): string
    {
        return \strtr(self::textOf('text.removeAccents', $value), self::BASE);
    }

    /** The value, or invalid_input under text.R5 when it is not UTF-8 text or is over 256 code points. */
    private static function textOf(string $fn, string $value): string
    {
        if (\preg_match('//u', $value) !== 1 || \mb_strlen($value, 'UTF-8') > self::MAX_CODE_POINTS) {
            throw new BrasilInterfaceException(ErrorKind::InvalidInput, $fn, "{$fn}: value is not text of 256 code points or fewer", rule: 'text.R5');
        }

        return $value;
    }
}
