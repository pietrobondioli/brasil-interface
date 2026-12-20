namespace BrasilInterface;

/// <summary>Result of <see cref="Cpf.GetInfo"/>.</summary>
public sealed record CpfInfo(string FiscalRegion, IReadOnlyList<string> States);

/// <summary>CPF: Receita Federal number for a natural person (11 digits, 2 check digits).</summary>
public static class Cpf
{
    private static readonly Shape ShapeOf = new(" .-", false, Digits.Decimal, [11]);
    private static readonly int[] W1 = [10, 9, 8, 7, 6, 5, 4, 3, 2];
    private static readonly int[] W2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2];
    private const string MaskPattern = "ddd.ddd.ddd-dd";

    // Fiscal region (position 9) to UFs, cpf.R6. Regions 5-8 are unconfirmed in the source.
    private static readonly Dictionary<char, IReadOnlyList<string>> Regions = new()
    {
        ['0'] = ["RS"],
        ['1'] = ["DF", "GO", "MS", "MT", "TO"],
        ['2'] = ["AC", "AM", "AP", "PA", "RO", "RR"],
        ['3'] = ["CE", "MA", "PI"],
        ['4'] = ["AL", "PB", "PE", "RN"],
        ['5'] = ["BA", "SE"],
        ['6'] = ["MG"],
        ['7'] = ["ES", "RJ"],
        ['8'] = ["SP"],
        ['9'] = ["PR", "SC"],
    };

    /// <summary>Both check digits match (R3, R4). Does not check the all-same rule.</summary>
    private static bool CheckDigitsOk(string s) =>
        Digits.Mod11(Digits.WeightedSum(s, W1)) == Digits.Value(s[9])
        && Digits.Mod11(Digits.WeightedSum(s, W2)) == Digits.Value(s[10]);

    private static bool Valid(string s) => !Digits.AllSame(s) && CheckDigitsOk(s);

    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && Valid(s);

    /// <summary>Options of <see cref="Format(string?, FormatOptions)"/>.</summary>
    public sealed record FormatOptions
    {
        public bool Obfuscate { get; init; }
    }

    public static string Format(string? value) => Format(value, new FormatOptions());

    /// <summary>Obfuscate (cpf.R8) keeps digits 4-9 only.</summary>
    public static string Format(string? value, FormatOptions options)
    {
        Options.Require(options, "cpf.format");
        string s = Normalise.Require("cpf.format", Normalise.Canonical(value, ShapeOf));
        return Digits.Mask(MaskPattern, options.Obfuscate ? $"***{s.Substring(3, 6)}**" : s);
    }

    public static string Parse(string? value) =>
        Normalise.Require("cpf.parse", Normalise.Canonical(value, ShapeOf));

    /// <summary>Options of <see cref="Generate(GenerateOptions)"/>.</summary>
    public sealed record GenerateOptions
    {
        public bool Formatted { get; init; }
    }

    /// <summary>Test data only: a generated CPF can belong to a real person.</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>Test data only: a generated CPF can belong to a real person.</summary>
    public static string Generate(GenerateOptions options)
    {
        Options.Require(options, "cpf.generate");
        string s;
        do
        {
            string b = Digits.RandomChars(9, Digits.Decimal);
            string withDv1 = b + Digits.Digit(Digits.Mod11(Digits.WeightedSum(b, W1)));
            s = withDv1 + Digits.Digit(Digits.Mod11(Digits.WeightedSum(withDv1, W2)));
        }
        while (!Valid(s));

        return options.Formatted ? Digits.Mask(MaskPattern, s) : s;
    }

    public static CpfInfo GetInfo(string? value)
    {
        string s = Normalise.Require("cpf.getInfo", Normalise.Canonical(value, ShapeOf));
        if (!Valid(s))
        {
            throw new BrasilInterfaceException(
                ErrorKind.InvalidCheckDigit,
                "cpf.getInfo",
                "cpf.getInfo: check digits do not match");
        }

        char region = s[8];
        return new CpfInfo(region.ToString(), Regions[region]);
    }
}
