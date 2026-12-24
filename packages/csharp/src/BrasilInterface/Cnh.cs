namespace BrasilInterface;

/// <summary>CNH: driver's licence number (11 digits, 2 check digits).</summary>
public static class Cnh
{
    private static readonly Shape ShapeOf = new(" ", false, Digits.Decimal, [11], "cnh.R1", new Steps("cnh.R3", "cnh.R2", "cnh.R1"));
    private static readonly int[] WDv1 = [9, 8, 7, 6, 5, 4, 3, 2, 1];
    private static readonly int[] WDv2 = [1, 2, 3, 4, 5, 6, 7, 8, 9];

    /// <summary>DV1, then DV2 from it (cnh.R4, R5), for the 9 base digits.</summary>
    private static (int Dv1, int Dv2) CheckDigits(string s)
    {
        int r1 = Digits.WeightedSum(s, WDv1) % 11;
        int dv1 = r1 == 10 ? 0 : r1;
        int dsc = r1 == 10 ? 2 : 0;
        int x2 = (Digits.WeightedSum(s, WDv2) % 11 - dsc + 11) % 11;
        return (dv1, x2 == 10 ? 0 : x2);
    }

    /// <summary>Check digits match (R4, R5), and the value is not all the same digit (R6).</summary>
    private static bool Valid(string s)
    {
        (int dv1, int dv2) = CheckDigits(s);
        return !Digits.AllSame(s) && dv1 == Digits.Value(s[9]) && dv2 == Digits.Value(s[10]);
    }

    /// <summary>True when the value is a valid CNH with its check digits right.</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && Valid(s);

    /// <summary>The CNH digits without the punctuation; raises invalid_argument for a value that is not one.</summary>
    public static string Parse(string? value) =>
        Normalise.Require("cnh.parse", value, ShapeOf);

    /// <summary>Test data only: a generated CNH can belong to a real person.</summary>
    public static string Generate() => Generate(Digits.SystemRandom);

    /// <summary>Generate with an injected random source; a base of one digit only is redrawn (all-same).</summary>
    internal static string Generate(Func<int, int> random)
    {
        string s;
        do
        {
            string b = Digits.RandomChars(9, Digits.Decimal, random);
            (int dv1, int dv2) = CheckDigits(b);
            s = b + Digits.Digit(dv1) + Digits.Digit(dv2);
        }
        while (!Valid(s));

        return s;
    }
}
