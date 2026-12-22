namespace BrasilInterface;

/// <summary>The Brazilian health card number (CNS): 15 digits, definitive (first digit 1 or 2) or provisional (7, 8 or 9) (cns.R1 to R7).</summary>
public static class Cns
{
    private static readonly Shape ShapeOf = new(" ", false, Digits.Decimal, [15], "cns.R1");
    private static readonly int[] Weights = [15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1];

    /// <summary>True when the value is a CNS with the right shape and check digits (cns.R1 to R7). Never throws for the value.</summary>
    public static bool IsValid(string? value) => Normalise.Canonical(value, ShapeOf) is { } s && ChecksOk(s);

    /// <summary>The 15 canonical digits, with no mask (DEC-105). Checks the shape only.</summary>
    public static string Format(string? value) => Require("cns.format", value);

    /// <summary>The 15-digit canonical form. Checks the shape only.</summary>
    public static string Parse(string? value) => Require("cns.parse", value);

    private static string Require(string function, string? value) =>
        Normalise.Canonical(value, ShapeOf) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");

    /// <summary>R2 when a character is not a digit, else R1 (the length).</summary>
    private static string RuleOf(string? value) =>
        Normalise.Bounded(value) is { } t && t.Replace(" ", string.Empty, StringComparison.Ordinal).Any(c => !char.IsAsciiDigit(c))
            ? "cns.R2"
            : "cns.R1";

    /// <summary>The first digit names the type (DEC-104): 1 or 2 is definitive, 7, 8 or 9 provisional.</summary>
    private static bool ChecksOk(string s) => s[0] switch
    {
        '1' or '2' => DefinitiveOk(s),
        '7' or '8' or '9' => Digits.WeightedSum(s, Weights) % 11 == 0,
        _ => false,
    };

    /// <summary>A definitive number: the check digit, or the R5 case where the remainder is 1 (R4 to R6).</summary>
    private static bool DefinitiveOk(string s)
    {
        int total = Digits.WeightedSum(s, Weights[..11]);
        if (total % 11 == 1)
        {
            return s.AsSpan(11, 3).SequenceEqual("001") && Digits.Value(s[14]) == 11 - (total + 2) % 11;
        }

        return s.AsSpan(11, 3).SequenceEqual("000") && Digits.Value(s[14]) == Digits.Mod11(total);
    }
}
