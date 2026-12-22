namespace BrasilInterface;

/// <summary>Result of <see cref="Isbn.GetInfo"/>.</summary>
public sealed record IsbnInfo(string Canonical, string Prefix, string CheckDigit);

/// <summary>The ISBN-13: 13 digits with the 978 or 979 prefix and a check digit (isbn.R1 to R8). ISBN-10 is out (DEC-115).</summary>
public static class Isbn
{
    private static readonly Shape ShapeOf = new("- ", false, Digits.Decimal, [13], "isbn.R1");
    private static readonly int[] Weights = [1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3];

    /// <summary>True when the value is an ISBN-13 with prefix 978 or 979 and the right check digit (isbn.R1 to R5). Never throws for the value.</summary>
    public static bool IsValid(string? value) => Normalise.Canonical(value, ShapeOf) is { } s && PrefixOk(s) && CheckDigitOf(s) == Digits.Value(s[12]);

    /// <summary>The 13 digits, with no hyphens. Checks the shape only (isbn.R6).</summary>
    public static string Format(string? value) => Require("isbn.format", value);

    /// <summary>The 13-digit canonical form. Checks the shape only (isbn.R7).</summary>
    public static string Parse(string? value) => Require("isbn.parse", value);

    /// <summary>The canonical form, the prefix and the check digit. invalid_input for a wrong shape or prefix (R3), invalid_check_digit for a wrong digit (R4).</summary>
    public static IsbnInfo GetInfo(string? value)
    {
        string s = Require("isbn.getInfo", value);
        if (!PrefixOk(s))
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, "isbn.getInfo", "isbn.R3", "isbn.getInfo: prefix is not 978 or 979");
        }

        if (CheckDigitOf(s) != Digits.Value(s[12]))
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidCheckDigit, "isbn.getInfo", "isbn.R4", "isbn.getInfo: wrong check digit");
        }

        return new IsbnInfo(s, s[..3], s[12..]);
    }

    private static string Require(string function, string? value) =>
        Normalise.Require(function, Normalise.Canonical(value, ShapeOf), ShapeOf);

    private static bool PrefixOk(string s) => s[..3] is "978" or "979";

    /// <summary>The first 12 digits weighted 1 and 3 alternately from the left, then (10 - S mod 10) mod 10 (R4).</summary>
    private static int CheckDigitOf(string s) => (10 - Digits.WeightedSum(s, Weights) % 10) % 10;
}
