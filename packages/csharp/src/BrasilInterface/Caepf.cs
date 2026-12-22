namespace BrasilInterface;

/// <summary>CAEPF: the rural producer register, 14 digits. Its first nine digits are a CPF base, and two check digits close it (caepf.R3 to R6).</summary>
public static class Caepf
{
    private static readonly Shape ShapeOf = new(".-/ ", false, Digits.Decimal, [14], "caepf.R1");
    private static readonly int[] W1 = [6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9];
    private static readonly int[] W2 = [5, 6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9];
    private const string MaskPattern = "ddd.ddd.ddd/ddd-dd";

    /// <summary>True when the value has 14 digits and its check digits are right (caepf.R1 to R6).</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && CheckDigitsOk(s);

    /// <summary>The CAEPF with its mask, XXX.XXX.XXX/XXX-XX (caepf.R7). The check digits are not checked.</summary>
    public static string Format(string? value) => Digits.Mask(MaskPattern, Require("caepf.format", value));

    /// <summary>The 14 digits without separators (caepf.R8). The check digits are not checked.</summary>
    public static string Parse(string? value) => Require("caepf.parse", value);

    /// <summary>DV1 and DV2 (caepf.R4, R5), then positions 13-14 are (dv1 × 10 + dv2 + 12) mod 100 (R6).</summary>
    private static bool CheckDigitsOk(string s)
    {
        int dv1 = Remainder(Digits.WeightedSum(s, W1));
        int dv2 = Remainder(Digits.WeightedSum(s[..12] + Digits.Digit(dv1), W2));
        return Digits.Value(s[12]) * 10 + Digits.Value(s[13]) == (dv1 * 10 + dv2 + 12) % 100;
    }

    /// <summary>Mod 11, with remainder 10 read as 0.</summary>
    private static int Remainder(int sum) => sum % 11 % 10;

    private static string Require(string function, string? value) =>
        Normalise.Canonical(value, ShapeOf) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");

    /// <summary>R2 when a character is neither a separator nor a digit, else R1 (the length, or a null value).</summary>
    private static string RuleOf(string? value) =>
        Normalise.Bounded(value) is { } t && t.Any(c => !ShapeOf.Separators.AsSpan().Contains(c) && !char.IsAsciiDigit(c))
            ? "caepf.R2"
            : "caepf.R1";
}
