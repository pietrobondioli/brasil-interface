namespace BrasilInterface;

/// <summary>RENAVAM: vehicle registration number (11 digits; 9-digit historical codes are padded).</summary>
public static class Renavam
{
    private static readonly Shape ShapeOf = new(" ", false, Digits.Decimal, [9, 11], "renavam.R1");
    private static readonly int[] W = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

    /// <summary>Canonical 11 digits. A 9-digit historical code gets 00 on the left (renavam.R3).</summary>
    private static string? Padded(string? value)
    {
        string? s = Normalise.Canonical(value, ShapeOf);
        return s is { Length: 9 } ? "00" + s : s;
    }

    /// <summary>(s * 10) mod 11, with 10 giving 0 (renavam.R6).</summary>
    private static int CheckDigit(string s)
    {
        int r = (Digits.WeightedSum(s, W) * 10) % 11;
        return r == 10 ? 0 : r;
    }

    /// <summary>True when the value is a valid RENAVAM with its check digit right.</summary>
    public static bool IsValid(string? value) =>
        Padded(value) is { } s && CheckDigit(s) == Digits.Value(s[10]);

    /// <summary>Test data only: a generated RENAVAM can belong to a real vehicle.</summary>
    public static string Generate()
    {
        string b = Digits.RandomChars(10, Digits.Decimal, Digits.SystemRandom);
        return b + Digits.Digit(CheckDigit(b));
    }
}
