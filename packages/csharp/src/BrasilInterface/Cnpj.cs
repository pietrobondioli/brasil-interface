namespace BrasilInterface;

/// <summary>Result of <see cref="Cnpj.GetInfo"/>: positions 1-8, 9-12 and 13-14.</summary>
public sealed record CnpjInfo(string Root, string Branch, string CheckDigits);

/// <summary>CNPJ: company number (14 characters, positions 1-12 may be letters since 07/2026).</summary>
public static class Cnpj
{
    private static readonly Shape ShapeOf = new(" ./-", true, Digits.AlnumUpper, [14], "cnpj.R1", new Steps("cnpj.R2", "cnpj.R1", "cnpj.R1"));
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

    /// <summary>The rule of the first wrong check digit (R5, then R6), or null when both match. CNPJ has no all-same rule.</summary>
    private static string? WrongDigitRule(string s)
    {
        if (Digits.Mod11(Digits.WeightedSum(s, W1)) != Digits.Value(s[12]))
        {
            return "cnpj.R5";
        }

        return Digits.Mod11(Digits.WeightedSum(s, W2)) != Digits.Value(s[13]) ? "cnpj.R6" : null;
    }

    /// <summary>True when the value is a valid CNPJ with its check digits right.</summary>
    public static bool IsValid(string? value) =>
        Canonical(value) is { } s && WrongDigitRule(s) is null;

    /// <summary>
    /// Root, branch and check digits of a valid CNPJ (R12). Throws for an invalid value and never returns partial info:
    /// invalid_input for the wrong shape, invalid_check_digit when R5 or R6 fails.
    /// </summary>
    public static CnpjInfo GetInfo(string? value)
    {
        string s = Canonical(value) ?? throw Normalise.Invalid("cnpj.getInfo", value, ShapeOf);
        string? rule = WrongDigitRule(s);
        if (rule is not null)
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidCheckDigit,
                "cnpj.getInfo",
                rule,
                "cnpj.getInfo: check digits do not match");
        }

        return new CnpjInfo(s[..8], s[8..12], s[12..]);
    }

    /// <summary>The CNPJ with the usual mask.</summary>
    public static string Format(string? value) =>
        Digits.Mask(MaskPattern, Canonical(value) ?? throw Normalise.Invalid("cnpj.format", value, ShapeOf));

    /// <summary>The CNPJ without the punctuation; raises invalid_argument for a value that is not one.</summary>
    public static string Parse(string? value) =>
        Canonical(value) ?? throw Normalise.Invalid("cnpj.parse", value, ShapeOf);

    /// <summary>Test data only: a generated CNPJ can belong to a real company.</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>Test data only: a generated CNPJ can belong to a real company.</summary>
    public static string Generate(GenerateOptions? options)
    {
        options ??= new GenerateOptions();
        string b = Digits.RandomChars(12, Digits.AlnumUpper, Digits.SystemRandom);
        string withDv1 = b + Digits.Digit(Digits.Mod11(Digits.WeightedSum(b, W1)));
        string s = withDv1 + Digits.Digit(Digits.Mod11(Digits.WeightedSum(withDv1, W2)));
        return options.Formatted ? Digits.Mask(MaskPattern, s) : s;
    }
}
