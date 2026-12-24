namespace BrasilInterface;

/// <summary>Inscricao estadual of SP (ie.R1, R2): 12 digits (commercial), or P and 12 digits (rural producer).</summary>
public static class Ie
{
    private static readonly Shape ShapeOf = new(".-/ ", true, "P0123456789", [12, 13], "ie.R2");
    private static readonly int[] W1 = [1, 3, 4, 5, 6, 7, 8, 10];
    private static readonly int[] W2 = [3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2];
    private const string CommercialMask = "ddd.ddd.ddd.ddd";
    private const string RuralMask = "d-dddddddd.d/ddd";

    /// <summary>Options of <see cref="IsValid(string?, string?, IsValidOptions?)"/>.</summary>
    public sealed record IsValidOptions
    {
        /// <summary>Checked, but both modes give the same answer for SP (ie.R8).</summary>
        public Mode Mode { get; init; }
    }

    /// <summary>Options of <see cref="Generate(GenerateOptions?)"/>.</summary>
    public sealed record GenerateOptions
    {
        /// <summary>The UF to generate for (ie.R10). Absent: a supported UF is drawn (SP today).</summary>
        public string? Uf { get; init; }

        /// <summary>Mask the generated number as ddd.ddd.ddd.ddd.</summary>
        public bool Formatted { get; init; }
    }

    /// <summary>The canonical form; P is allowed only first, and only on the 13-character rural form.</summary>
    private static string? Canonical(string? value)
    {
        string? s = Normalise.Canonical(value, ShapeOf);
        bool rural = s?.Length == 13;
        return s is null || s.AsSpan(rural ? 1 : 0).IndexOf('P') >= 0 || (rural && s[0] != 'P') ? null : s;
    }

    /// <summary>The last digit of the sum mod 11, so remainder 10 gives 0 (R3, R4, R5).</summary>
    private static int Digit(string chars, int[] weights) => (Digits.WeightedSum(chars, weights) % 11) % 10;

    private static bool CheckDigitsOk(string s) =>
        s.Length == 12
            ? Digit(s, W1) == Digits.Value(s[8]) && Digit(s, W2) == Digits.Value(s[11])
            : Digit(s[1..], W1) == Digits.Value(s[9]);

    /// <summary>The UF must be one whose rules are written: SP (R1). Runs before the value is read (C-SIG-1).</summary>
    private static void RequireSupported(string function, string? uf)
    {
        if (Uf.Of(function, uf) != "SP")
        {
            throw new BrasilInterfaceException(ErrorKind.Unsupported, function, "ie.R1", $"{function}: only SP has rules");
        }
    }

    /// <summary>Checks an inscription for a UF with the default options. Only SP is supported; other UFs raise unsupported.</summary>
    public static bool IsValid(string? value, string? uf) => IsValid(value, uf, new IsValidOptions());

    /// <summary>`mode` is checked but changes nothing: both SP forms are current (R8).</summary>
    public static bool IsValid(string? value, string? uf, IsValidOptions? options)
    {
        options ??= new IsValidOptions();
        RequireSupported("ie.isValid", uf);
        return Canonical(value) is { } s && CheckDigitsOk(s);
    }

    /// <summary>The inscription with the mask of its UF.</summary>
    public static string Format(string? value, string? uf)
    {
        RequireSupported("ie.format", uf);
        string s = Canonical(value) ?? throw Normalise.Invalid("ie.format", value, ShapeOf);
        return Digits.Mask(s.Length == 12 ? CommercialMask : RuralMask, s);
    }

    /// <summary>The inscription digits without the mask.</summary>
    public static string Parse(string? value, string? uf)
    {
        RequireSupported("ie.parse", uf);
        return Canonical(value) ?? throw Normalise.Invalid("ie.parse", value, ShapeOf);
    }

    /// <summary>Test data only: a generated SP registration can belong to a real company.</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>
    /// A random valid SP registration, commercial form (R10). Test data only: it can belong to a real company.
    /// Checks the options first, then the UF when one is given: invalid_argument for a UF that is not one of the 27,
    /// unsupported for one other than SP.
    /// </summary>
    public static string Generate(GenerateOptions? options)
    {
        options ??= new GenerateOptions();
        if (options.Uf is not null)
        {
            RequireSupported("ie.generate", options.Uf);
        }
        string head = Digits.RandomChars(8, Digits.Decimal, Digits.SystemRandom);
        string s = head + Digits.Digit(Digit(head, W1)) + Digits.RandomChars(2, Digits.Decimal, Digits.SystemRandom);
        string full = s + Digits.Digit(Digit(s, W2));
        return options.Formatted ? Digits.Mask(CommercialMask, full) : full;
    }
}
