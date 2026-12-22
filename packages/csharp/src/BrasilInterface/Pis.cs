namespace BrasilInterface;

/// <summary>PIS/PASEP/NIT: 11 digits, one check digit.</summary>
public static class Pis
{
    private static readonly Shape ShapeOf = new(" .-", false, Digits.Decimal, [11], "pis.R1");
    private static readonly int[] W = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    private const string MaskPattern = "ddd.ddddd.dd-d";
    private const string AllZeros = "00000000000";
    /// <summary>Options of <see cref="Generate(GenerateOptions?)"/>.</summary>
    public sealed record GenerateOptions
    {
        /// <summary>Mask the generated number.</summary>
        public bool Formatted { get; init; }
    }


    /// <summary>The check digit matches (R3-R5), and the value is not 00000000000 (R6).</summary>
    private static bool Valid(string s) =>
        s != AllZeros && Digits.Mod11(Digits.WeightedSum(s, W)) == Digits.Value(s[10]);

    /// <summary>True when the value is a valid PIS with its check digit right.</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && Valid(s);

    /// <summary>The PIS with the usual mask.</summary>
    public static string Format(string? value) =>
        Digits.Mask(MaskPattern, Normalise.Require("pis.format", Normalise.Canonical(value, ShapeOf), ShapeOf));

    /// <summary>The PIS digits without the punctuation; raises invalid_argument for a value that is not one.</summary>
    public static string Parse(string? value) =>
        Normalise.Require("pis.parse", Normalise.Canonical(value, ShapeOf), ShapeOf);

    /// <summary>Test data only: a generated PIS can belong to a real person.</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>Test data only: a generated PIS can belong to a real person.</summary>
    public static string Generate(GenerateOptions? options) => Generate(options, Digits.SystemRandom);

    /// <summary>Generate with an injected random source; a base of zeros is redrawn (all-zero value, R6).</summary>
    internal static string Generate(GenerateOptions? options, Func<int, int> random)
    {
        Options.Require(options, "pis.generate");
        string s;
        do
        {
            string b = Digits.RandomChars(10, Digits.Decimal, random);
            s = b + Digits.Digit(Digits.Mod11(Digits.WeightedSum(b, W)));
        }
        while (!Valid(s));

        return options.Formatted ? Digits.Mask(MaskPattern, s) : s;
    }
}
