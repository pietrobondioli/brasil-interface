using System.Globalization;
using System.Linq;
using System.Text;

namespace BrasilInterface;

/// <summary>SUFRAMA registration: 8 or 9 digits, the 9th a check digit (suframa.R1 to R5). Test data only for Generate.</summary>
public static class Suframa
{
    private static readonly Shape ShapeOf = new("", false, Digits.Decimal, [8, 9], "suframa.R1");
    private static readonly int[] W = [9, 8, 7, 6, 5, 4, 3, 2];

    /// <summary>True when the value is 8 or 9 digits, has no 00 prefix (suframa.R4) and its check digit is right (suframa.R5). Never throws for a bad value.</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && Valid(Nine(s));

    /// <summary>The 9-digit canonical form (suframa.R3). Checks the shape and the 00 prefix (suframa.R4), not the check digit.</summary>
    public static string Format(string? value) => Shaped("suframa.format", value);

    /// <summary>The same result as Format: the sources give no mask.</summary>
    public static string Parse(string? value) => Shaped("suframa.parse", value);

    /// <summary>A random registration that passes IsValid. Test data only.</summary>
    public static string Generate()
    {
        string body = (Digits.SystemRandom(99) + 1).ToString("00", CultureInfo.InvariantCulture)
            + Digits.RandomChars(6, Digits.Decimal, Digits.SystemRandom);
        return body + Digits.Digit(CheckDigit(body));
    }

    private static string Require(string function, string? value) =>
        Normalise.Canonical(value, ShapeOf) ?? throw new BrasilInterfaceException(
            ErrorKind.InvalidInput,
            function,
            RuleOf(value),
            $"{function}: value has the wrong shape");

    /// <summary>The 9-digit form; a 00 prefix is InvalidInput naming suframa.R4 (C-SIG-2).</summary>
    private static string Shaped(string function, string? value)
    {
        string n = Nine(Require(function, value));
        if (n.StartsWith("00", StringComparison.Ordinal))
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, "suframa.R4", $"{function}: value starts with 00");
        }

        return n;
    }

    /// <summary>R2 when a character is neither a letter nor a digit, else R1 (letters, non-ASCII digits, length, a null value).</summary>
    private static string RuleOf(string? value) =>
        Normalise.Bounded(value) is { } t && t.EnumerateRunes().Any(r => !IsLetterOrNumber(r))
            ? "suframa.R2"
            : "suframa.R1";

    /// <summary>A letter or a number, as TS checks it with \p{L}\p{N}.</summary>
    private static bool IsLetterOrNumber(Rune r) =>
        Rune.GetUnicodeCategory(r) is <= UnicodeCategory.OtherLetter
            or >= UnicodeCategory.DecimalDigitNumber and <= UnicodeCategory.OtherNumber;

    /// <summary>An 8-digit value gets one 0 on the left (suframa.R3).</summary>
    private static string Nine(string digits) => digits.Length == 8 ? "0" + digits : digits;

    private static bool Valid(string v) =>
        !v.StartsWith("00", StringComparison.Ordinal) && Digits.Value(v[8]) == CheckDigit(v[..8]);

    /// <summary>The check digit of the first 8 digits (suframa.R5).</summary>
    private static int CheckDigit(string body) => Digits.Mod11(Digits.WeightedSum(body, W));
}
