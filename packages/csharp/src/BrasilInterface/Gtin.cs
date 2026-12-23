namespace BrasilInterface;

/// <summary>Result of <see cref="Gtin.GetInfo"/>.</summary>
public sealed record GtinInfo(string Type, string Value, string CheckDigit);

/// <summary>The GTIN: 8, 12, 13 or 14 digits, the last one a check digit (gtin.R1 to R6).</summary>
public static class Gtin
{
    private static readonly Shape ShapeOf = new(" ", false, Digits.Decimal, [8, 12, 13, 14], "gtin.R1");

    /// <summary>True when the value has 8, 12, 13 or 14 digits and the right check digit (gtin.R1 to R4). Never throws for the value.</summary>
    public static bool IsValid(string? value) => Normalise.Canonical(value, ShapeOf) is { } s && CheckDigitOf(s) == Digits.Value(s[^1]);

    /// <summary>The type from the length, the canonical digits and the check digit. invalid_input for a wrong length (R1), invalid_check_digit for a wrong digit (R3).</summary>
    public static GtinInfo GetInfo(string? value)
    {
        string s = Require("gtin.getInfo", value);
        if (CheckDigitOf(s) != Digits.Value(s[^1]))
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidCheckDigit, "gtin.getInfo", "gtin.R3", "gtin.getInfo: wrong check digit");
        }

        return new GtinInfo($"GTIN-{s.Length}", s, s[^1].ToString());
    }

    private static string Require(string function, string? value) =>
        Normalise.Require(function, Normalise.Canonical(value, ShapeOf), ShapeOf);

    /// <summary>The check digit of the data digits: weights 3 and 1 counting from the right, then (10 - S mod 10) mod 10 (R2, R3).</summary>
    private static int CheckDigitOf(string s)
    {
        int sum = 0;
        for (int i = 0; i < s.Length - 1; i++)
        {
            sum += Digits.Value(s[i]) * ((s.Length - i) % 2 == 0 ? 3 : 1);
        }

        return (10 - sum % 10) % 10;
    }
}
