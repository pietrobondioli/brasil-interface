namespace BrasilInterface;

/// <summary>CNPJ: company number (14 characters, positions 1-12 may be letters since 07/2026).</summary>
public static class Cnpj
{
    private static readonly Shape ShapeOf = new(" ./-", true, Digits.AlnumUpper, [14], "cnpj.R1");
    private static readonly int[] W1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    private static readonly int[] W2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    private const string MaskPattern = "dd.ddd.ddd/dddd-dd";
    /// <summary>Options of <see cref="Generate(GenerateOptions?)"/>.</summary>
    public sealed record GenerateOptions
    {
        /// <summary>Mask the generated number.</summary>
        public bool Formatted { get; init; }
    }


    /// <summary>Canonical form, with positions 13-14 digits (cnpj.R1).</summary>
    private static string? Canonical(string? value)
    {
        string? s = Normalise.Canonical(value, ShapeOf);
        return s is not null && s.AsSpan(12).IndexOfAnyExcept(Digits.DecimalChars) < 0 ? s : null;
    }

    /// <summary>Both check digits match (R5, R6). CNPJ has no all-same rule.</summary>
    private static bool Valid(string s) =>
        Digits.Mod11(Digits.WeightedSum(s, W1)) == Digits.Value(s[12])
        && Digits.Mod11(Digits.WeightedSum(s, W2)) == Digits.Value(s[13]);

    /// <summary>True when the value is a valid CNPJ with its check digits right.</summary>
    public static bool IsValid(string? value) =>
        Canonical(value) is { } s && Valid(s);

    /// <summary>The CNPJ with the usual mask.</summary>
    public static string Format(string? value) =>
        Digits.Mask(MaskPattern, Normalise.Require("cnpj.format", Canonical(value), ShapeOf));

    /// <summary>The CNPJ without the punctuation; raises invalid_argument for a value that is not one.</summary>
    public static string Parse(string? value) =>
        Normalise.Require("cnpj.parse", Canonical(value), ShapeOf);

    /// <summary>Test data only: a generated CNPJ can belong to a real company.</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>Test data only: a generated CNPJ can belong to a real company.</summary>
    public static string Generate(GenerateOptions? options)
    {
        Options.Require(options, "cnpj.generate");
        string b = Digits.RandomChars(12, Digits.AlnumUpper, Digits.SystemRandom);
        string withDv1 = b + Digits.Digit(Digits.Mod11(Digits.WeightedSum(b, W1)));
        string s = withDv1 + Digits.Digit(Digits.Mod11(Digits.WeightedSum(withDv1, W2)));
        return options.Formatted ? Digits.Mask(MaskPattern, s) : s;
    }
}
