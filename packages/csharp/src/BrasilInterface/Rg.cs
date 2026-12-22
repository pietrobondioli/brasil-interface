namespace BrasilInterface;

/// <summary>
/// RG, the state identity number. SP, RJ and MG have a check digit (rg.R2 to R7). Other UFs are checked for shape only
/// (rg.R8, R9). The shape is per UF, so the rule of a bad value is the UF's own (rg.R2, R4, R6, R8).
/// </summary>
public static class Rg
{
    private static readonly Shape Sp = new(". -", true, "0123456789X", [9], "rg.R2");
    private static readonly Shape Rj = new(". -", true, Digits.Decimal, [8], "rg.R4");
    private static readonly Shape Mg = new(". -", true, "M" + Digits.Decimal, [8, 9], "rg.R6");
    private static readonly Shape Other = new(". -", true, Digits.AlnumUpper, [], "rg.R8");
    private static readonly int[] SpW = [2, 3, 4, 5, 6, 7, 8, 9];
    private static readonly int[] RjW = [2, 1, 2, 1, 2, 1, 2];
    private static readonly string[] CheckedUfs = ["SP", "RJ", "MG"];

    /// <summary>Options of <see cref="IsValid(string?, string?, IsValidOptions?)"/>.</summary>
    public sealed record IsValidOptions
    {
        /// <summary>Checks the check digit of SP, RJ and MG (rg.R3, R5, R7). True for other UFs raises unsupported (rg.R9).</summary>
        public bool CheckDigit { get; init; } = true;
    }

    /// <summary>Options of <see cref="Generate(GenerateOptions?)"/>.</summary>
    public sealed record GenerateOptions
    {
        /// <summary>The UF to draw for: SP, RJ or MG (rg.R10). Absent: one of the three at random.</summary>
        public string? Uf { get; init; }

        /// <summary>Mask SP as dd.ddd.ddd-d and RJ as d.ddd.ddd-d.</summary>
        public bool Formatted { get; init; }
    }

    /// <summary>Checks an RG with the default options: the check digit is checked (rg.R9 for other UFs).</summary>
    public static bool IsValid(string? value, string? uf) => IsValid(value, uf, new IsValidOptions());

    /// <summary>True when the value has the UF's shape and, with checkDigit, its check digit (rg.R1 to R7).</summary>
    public static bool IsValid(string? value, string? uf, IsValidOptions? options)
    {
        Options.Require(options, "rg.isValid");
        string u = Uf.Of("rg.isValid", uf, "rg.R1");
        if (options.CheckDigit && !CheckedUfs.Contains(u))
        {
            throw new BrasilInterfaceException(ErrorKind.Unsupported, "rg.isValid", "rg.R9", $"rg.isValid: {u} has no check digit rule");
        }

        return Canonical(u, value) is { } s && (!options.CheckDigit || CheckDigitOk(u, s));
    }

    /// <summary>The RG with the mask of its UF (rg.R2, R4, R6, R8). The check digit is not checked.</summary>
    public static string Format(string? value, string? uf)
    {
        string u = Uf.Of("rg.format", uf, "rg.R1");
        return Mask(u, Require("rg.format", u, value));
    }

    /// <summary>The canonical RG of the UF (rg.R2, R4, R6, R8). The check digit is not checked.</summary>
    public static string Parse(string? value, string? uf)
    {
        string u = Uf.Of("rg.parse", uf, "rg.R1");
        return Require("rg.parse", u, value);
    }

    /// <summary>Test data only: a generated RG can belong to a real person.</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>Test data only: a generated RG can belong to a real person. No uf draws SP, RJ or MG (rg.R10).</summary>
    public static string Generate(GenerateOptions? options)
    {
        Options.Require(options, "rg.generate");
        string u = options.Uf is null
            ? CheckedUfs[Digits.SystemRandom(CheckedUfs.Length)]
            : Uf.Of("rg.generate", options.Uf, "rg.R1");
        if (!CheckedUfs.Contains(u))
        {
            throw new BrasilInterfaceException(ErrorKind.Unsupported, "rg.generate", "rg.R10", $"rg.generate: {u} is not generated");
        }

        string s = Make(u);
        return options.Formatted ? Mask(u, s) : s;
    }

    /// <summary>Random base digits, then the check digit (rg.R3, R5, R7).</summary>
    private static string Make(string uf)
    {
        string b = Digits.RandomChars(uf == "SP" ? 8 : 7, Digits.Decimal, Digits.SystemRandom);
        return uf switch
        {
            "SP" => b + SpDigit(b),
            "RJ" => b + RjDigit(b),
            _ => "M" + b + RjDigit(b),
        };
    }

    private static Shape ShapeOf(string uf) => uf switch
    {
        "SP" => Sp,
        "RJ" => Rj,
        "MG" => Mg,
        _ => Other,
    };

    /// <summary>The canonical value of the UF, or null when it breaks the UF's shape (R2, R4, R6, R8).</summary>
    private static string? Canonical(string uf, string? value)
    {
        string? s = Normalise.Canonical(value, ShapeOf(uf));
        return uf switch
        {
            "SP" => s is not null && s.AsSpan(0, 8).IndexOfAnyExcept(Digits.DecimalChars) < 0 ? s : null,
            "RJ" => s,
            "MG" => s is null ? null : MgCanonical(s),
            _ => s is { Length: > 0 } ? s : null,
        };
    }

    /// <summary>MG: an optional M, then eight digits. The canonical form has the M (R6).</summary>
    private static string? MgCanonical(string s)
    {
        string digits = s[0] == 'M' ? s[1..] : s;
        return digits.Length == 8 && digits.AsSpan().IndexOfAnyExcept(Digits.DecimalChars) < 0 ? "M" + digits : null;
    }

    private static string Require(string function, string uf, string? value) =>
        Normalise.Require(function, Canonical(uf, value), ShapeOf(uf));

    /// <summary>The check digit of a canonical value of a UF that has one (R3, R5, R7).</summary>
    private static bool CheckDigitOk(string uf, string s) => uf switch
    {
        "SP" => s[8] == SpDigit(s[..8]),
        "RJ" => s[7] == RjDigit(s[..7]),
        _ => s[8] == RjDigit(s[1..8]),
    };

    /// <summary>SP check character (R3): 11 minus (s mod 11), with 11 giving 0 and 10 giving X.</summary>
    private static char SpDigit(string eight)
    {
        int check = 11 - Digits.WeightedSum(eight, SpW) % 11;
        return check switch
        {
            11 => '0',
            10 => 'X',
            _ => Digits.Digit(check),
        };
    }

    /// <summary>RJ and MG check digit (R5) over seven digits: a product of 10 or more counts its two digits.</summary>
    private static char RjDigit(string seven)
    {
        int sum = 0;
        for (int i = 0; i < RjW.Length; i++)
        {
            int p = Digits.Value(seven[i]) * RjW[i];
            sum += p >= 10 ? p / 10 + p % 10 : p;
        }

        return Digits.Digit((10 - sum % 10) % 10);
    }

    /// <summary>The UF's mask (R2, R4). MG and other UFs have none.</summary>
    private static string Mask(string uf, string s) => uf switch
    {
        "SP" => Digits.Mask("dd.ddd.ddd-d", s),
        "RJ" => Digits.Mask("d.ddd.ddd-d", s),
        _ => s,
    };
}
