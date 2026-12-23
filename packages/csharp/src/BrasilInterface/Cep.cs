namespace BrasilInterface;

/// <summary>Result of <see cref="Cep.GetState"/>: the UF that owns the CEP's range (cep.R19).</summary>
public sealed record CepState(string Uf);

/// <summary>CEP: the Correios postal code, 8 digits. It has no check digit, so IsValid checks the form only (cep.R4, R5).</summary>
public static class Cep
{
    private static readonly Shape ShapeOf = new(" .-", false, Digits.Decimal, [8], "cep.R1", new Steps("cep.R2", "cep.R3", "cep.R1"));
    private const string MaskPattern = "ddddd-ddd";

    /// <summary>One row of the range table: the first and last CEP of the block, and its UF (empty when none).</summary>
    private sealed record CepRange(string Start, string End, string Uf);

    private static readonly Lazy<IReadOnlyList<CepRange>> Ranges = new(() =>
        CepCepRangesData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => new CepRange(cells[0], cells[1], cells[2]))
            .ToList());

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
        Digits.Mask(MaskPattern, Normalise.Require("cep.format", value, ShapeOf));

    /// <summary>The canonical form: 8 digits, no mask. A value of the wrong shape is invalid_input (cep.R1 to R3).</summary>
    public static string Parse(string? value) => Normalise.Require("cep.parse", value, ShapeOf);

    /// <summary>The UF that owns the CEP's range (cep.R19). A value of the wrong shape is invalid_input (cep.R1 to R3); 00000000 to 00999999 is out_of_range (cep.R21); a CEP in a range with no UF is unsupported (cep.R20).</summary>
    public static CepState GetState(string? value)
    {
        string s = Normalise.Require("cep.getState", value, ShapeOf);
        if (string.CompareOrdinal(s, "01000000") < 0)
        {
            throw new BrasilInterfaceException(ErrorKind.OutOfRange, "cep.getState", "cep.R21", "cep.getState: 00000000 to 00999999 is out of range");
        }

        // The table covers 01000000 to 99999999 with no gap (cep.R22): the first range that ends at or after s holds it.
        string uf = Ranges.Value.First(range => string.CompareOrdinal(s, range.End) <= 0).Uf;
        if (uf.Length == 0)
        {
            throw new BrasilInterfaceException(ErrorKind.Unsupported, "cep.getState", "cep.R20", "cep.getState: no UF for this CEP range");
        }

        return new CepState(uf);
    }

    /// <summary>Test data only: a generated CEP can be one in use.</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>Test data only: a generated CEP can be one in use.</summary>
    public static string Generate(GenerateOptions? options)
    {
        options ??= new GenerateOptions();
        string s = Digits.RandomChars(8, Digits.Decimal, Digits.SystemRandom);
        return options.Formatted ? Digits.Mask(MaskPattern, s) : s;
    }
}
