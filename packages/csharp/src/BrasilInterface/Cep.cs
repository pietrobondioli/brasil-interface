namespace BrasilInterface;

/// <summary>CEP: the Correios postal code, 8 digits. It has no check digit, so IsValid checks the form only (cep.R4, R5).</summary>
public static class Cep
{
    private static readonly Shape ShapeOf = new(" .-", false, Digits.Decimal, [8], "cep.R1");
    private const string MaskPattern = "ddddd-ddd";

    /// <summary>Options of <see cref="Generate(GenerateOptions?)"/>.</summary>
    public sealed record GenerateOptions
    {
        /// <summary>Mask the generated code as 00000-000 (cep.R6).</summary>
        public bool Formatted { get; init; }
    }

    /// <summary>True when the value has 8 digits after normalisation (cep.R1 to R5). Existence is not checked.</summary>
    public static bool IsValid(string? value) => Normalise.Canonical(value, ShapeOf) is not null;

    /// <summary>The CEP with its mask, 00000-000 (cep.R6).</summary>
    public static string Format(string? value) =>
        Digits.Mask(MaskPattern, Normalise.RequireValue("cep.format", value, ShapeOf));

    /// <summary>Test data only: a generated CEP can be one in use.</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>Test data only: a generated CEP can be one in use.</summary>
    public static string Generate(GenerateOptions? options)
    {
        Options.Require(options, "cep.generate");
        string s = Digits.RandomChars(8, Digits.Decimal, Digits.SystemRandom);
        return options.Formatted ? Digits.Mask(MaskPattern, s) : s;
    }
}
