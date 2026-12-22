namespace BrasilInterface;

/// <summary>Result of <see cref="Cpf.GetInfo"/>.</summary>
public sealed record CpfInfo(string FiscalRegion, IReadOnlyList<string> States);

/// <summary>CPF: Receita Federal number for a natural person (11 digits, 2 check digits).</summary>
public static class Cpf
{
    private static readonly Shape ShapeOf = new(" .-", false, Digits.Decimal, [11], "cpf.R1");
    private static readonly int[] W1 = [10, 9, 8, 7, 6, 5, 4, 3, 2];
    private static readonly int[] W2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2];
    private const string MaskPattern = "ddd.ddd.ddd-dd";
    /// <summary>Options of <see cref="Format(string?, FormatOptions?)"/>.</summary>
    public sealed record FormatOptions
    {
        /// <summary>Hides every digit but 4 to 9 (cpf.R8).</summary>
        public bool Obfuscate { get; init; }
    }

    /// <summary>Options of <see cref="Generate(GenerateOptions?)"/>.</summary>
    public sealed record GenerateOptions
    {
        /// <summary>Mask the generated number.</summary>
        public bool Formatted { get; init; }
    }


    /// <summary>Both check digits match (R3, R4). Does not check the all-same rule.</summary>
    private static bool CheckDigitsOk(string s) =>
        Digits.Mod11(Digits.WeightedSum(s, W1)) == Digits.Value(s[9])
        && Digits.Mod11(Digits.WeightedSum(s, W2)) == Digits.Value(s[10]);

    /// <summary>The rule a wrong check digit breaks: cpf.R3 for the first, cpf.R4 for the second.</summary>
    private static string WrongDigitRule(string s) =>
        Digits.Mod11(Digits.WeightedSum(s, W1)) == Digits.Value(s[9]) ? "cpf.R4" : "cpf.R3";

    private static bool Valid(string s) => !Digits.AllSame(s) && CheckDigitsOk(s);

    /// <summary>True when the value is a valid CPF.</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && Valid(s);

    /// <summary>The CPF with the usual mask.</summary>
    public static string Format(string? value) => Format(value, new FormatOptions());

    /// <summary>Obfuscate (cpf.R8) keeps digits 4-9 only.</summary>
    public static string Format(string? value, FormatOptions? options)
    {
        Options.Require(options, "cpf.format");
        string s = Normalise.Require("cpf.format", Normalise.Canonical(value, ShapeOf), ShapeOf);
        return Digits.Mask(MaskPattern, options.Obfuscate ? $"***{s.Substring(3, 6)}**" : s);
    }

    /// <summary>The CPF digits without the punctuation; raises invalid_argument for a value that is not a CPF.</summary>
    public static string Parse(string? value) =>
        Normalise.Require("cpf.parse", Normalise.Canonical(value, ShapeOf), ShapeOf);

    /// <summary>Test data only: a generated CPF can belong to a real person.</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>Test data only: a generated CPF can belong to a real person.</summary>
    public static string Generate(GenerateOptions? options) => Generate(options, Digits.SystemRandom);

    /// <summary>Generate with an injected random source; a base of one digit only is redrawn (all-same).</summary>
    internal static string Generate(GenerateOptions? options, Func<int, int> random)
    {
        Options.Require(options, "cpf.generate");
        string s;
        do
        {
            string b = Digits.RandomChars(9, Digits.Decimal, random);
            string withDv1 = b + Digits.Digit(Digits.Mod11(Digits.WeightedSum(b, W1)));
            s = withDv1 + Digits.Digit(Digits.Mod11(Digits.WeightedSum(withDv1, W2)));
        }
        while (!Valid(s));

        return options.Formatted ? Digits.Mask(MaskPattern, s) : s;
    }

    /// <summary>The fiscal region and the states of a CPF.</summary>
    public static CpfInfo GetInfo(string? value)
    {
        string s = Normalise.Require("cpf.getInfo", Normalise.Canonical(value, ShapeOf), ShapeOf);
        if (Digits.AllSame(s))
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidInput,
                "cpf.getInfo",
                "cpf.R5",
                "cpf.getInfo: all digits are the same");
        }

        if (!CheckDigitsOk(s))
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidCheckDigit,
                "cpf.getInfo",
                WrongDigitRule(s),
                "cpf.getInfo: check digits do not match");
        }

        string region = s[8].ToString();
        return new CpfInfo(region, Data.CpfRegions[region]);
    }
}
