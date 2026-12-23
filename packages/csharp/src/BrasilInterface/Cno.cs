namespace BrasilInterface;

/// <summary>CNO: the Cadastro Nacional de Obras, 12 digits with one check digit (cno.R3).</summary>
public static class Cno
{
    private static readonly Shape ShapeOf = new(".-/ ", false, Digits.Decimal, [12], "cno.R1", new Steps("cno.R2", "cno.R2", "cno.R1"));
    private static readonly int[] W = [7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4];
    private const string MaskPattern = "dd.ddd.ddddd/dd";

    /// <summary>True when the value has 12 digits and its check digit is right (cno.R1 to R3).</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && Digits.Value(s[11]) == CheckDigit(s);

    /// <summary>The CNO with its mask, XX.XXX.XXXXX/XX (cno.R4). The check digit is not checked.</summary>
    public static string Format(string? value) => Digits.Mask(MaskPattern, Normalise.Require("cno.format", value, ShapeOf));

    /// <summary>The 12 digits without separators (cno.R5). The check digit is not checked.</summary>
    public static string Parse(string? value) => Normalise.Require("cno.parse", value, ShapeOf);

    /// <summary>The check digit of the first 11 digits (cno.R3).</summary>
    private static int CheckDigit(string s)
    {
        int sum = Digits.WeightedSum(s, W);
        int t = sum / 10 % 10 + sum % 10;
        return (10 - t % 10) % 10;
    }

}
