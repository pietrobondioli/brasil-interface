namespace BrasilInterface;

/// <summary>CEI: the Cadastro Especifico do INSS, 12 digits with one check digit (cei.R3).</summary>
public static class Cei
{
    private static readonly Shape ShapeOf = new(".-/ ", false, Digits.Decimal, [12], "cei.R1");
    private static readonly int[] W = [7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4];
    private const string MaskPattern = "dd.ddd.ddddd/dd";

    /// <summary>True when the value has 12 digits and its check digit is right (cei.R1 to R3).</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && Digits.Value(s[11]) == CheckDigit(s);

    /// <summary>The CEI with its mask, XX.XXX.XXXXX/XX (cei.R4). The check digit is not checked.</summary>
    public static string Format(string? value) => Digits.Mask(MaskPattern, Require("cei.format", value));

    /// <summary>The 12 digits without separators (cei.R5). The check digit is not checked.</summary>
    public static string Parse(string? value) => Require("cei.parse", value);

    /// <summary>The check digit of the first 11 digits (cei.R3).</summary>
    private static int CheckDigit(string s)
    {
        int sum = Digits.WeightedSum(s, W);
        int t = sum / 10 % 10 + sum % 10;
        return (10 - t % 10) % 10;
    }

    private static string Require(string function, string? value) =>
        Normalise.Canonical(value, ShapeOf) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");

    /// <summary>R2 when a character is neither a separator nor a digit, else R1 (the length, or a null value).</summary>
    private static string RuleOf(string? value) =>
        Normalise.Bounded(value) is { } t && t.Any(c => !ShapeOf.Separators.AsSpan().Contains(c) && !char.IsAsciiDigit(c))
            ? "cei.R2"
            : "cei.R1";
}
