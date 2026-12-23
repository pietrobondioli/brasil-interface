using System.Linq;
using System.Text;

namespace BrasilInterface;

/// <summary>Result of <see cref="LicensePlate.GetFormat"/>: <c>mercosul</c> or <c>legacy</c>.</summary>
public sealed record LicensePlateFormat(string Format);

/// <summary>The two plate formats: Mercosul LLLNLNN (licensePlate.R4) and legacy LLLNNNN (licensePlate.R5).</summary>
public enum PlateFormat
{
    /// <summary>LLLNLNN, the Mercosul pattern. The default.</summary>
    Mercosul,
    /// <summary>LLLNNNN, the older pattern, still valid.</summary>
    Legacy,
}

/// <summary>Brazilian vehicle plate (PIV): 7 characters in one of two formats, with no check digit.</summary>
public static class LicensePlate
{
    private static readonly Shape ShapeOf = new("- ", true, Digits.AlnumUpper, [7], "licensePlate.R1");
    private const string MercosulPattern = "LLLNLNN";
    private const string LegacyPattern = "LLLNNNN";
    private const string Letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

    /// <summary>Options of <see cref="Generate(GenerateOptions?)"/>.</summary>
    public sealed record GenerateOptions
    {
        /// <summary>Mask a legacy plate as AAA-1111 (licensePlate.R8).</summary>
        public bool Formatted { get; init; }

        /// <summary>The format to draw (licensePlate.R13). Mercosul when absent.</summary>
        public PlateFormat PlateFormat { get; init; } = PlateFormat.Mercosul;
    }

    /// <summary>The plate is valid in either format (licensePlate.R6). The value is already canonical.</summary>
    public static bool IsValid(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && FormatOf(s) is not null;

    /// <summary>The plate with its display mask: AAA-1111 for legacy, AAA1A11 for Mercosul (licensePlate.R8).</summary>
    public static string Format(string? value)
    {
        string s = Require("licensePlate.format", value);
        return FormatOf(s) is null ? throw NotAPlate("licensePlate.format", "licensePlate.R4") : Mask(s);
    }

    /// <summary>The canonical 7-character form of a valid plate, with no mask (licensePlate.R14).</summary>
    public static string Parse(string? value)
    {
        string s = Require("licensePlate.parse", value);
        return FormatOf(s) is null ? throw NotAPlate("licensePlate.parse", "licensePlate.R4") : s;
    }

    /// <summary>The format of a valid plate: mercosul or legacy (licensePlate.R9).</summary>
    public static LicensePlateFormat GetFormat(string? value)
    {
        string s = Require("licensePlate.getFormat", value);
        return FormatOf(s) switch
        {
            PlateFormat.Mercosul => new LicensePlateFormat("mercosul"),
            PlateFormat.Legacy => new LicensePlateFormat("legacy"),
            _ => throw NotAPlate("licensePlate.getFormat", "licensePlate.R9"),
        };
    }

    /// <summary>A legacy plate in the Mercosul form: its 5th position, a digit, becomes a letter (0 to A ... 9 to J, licensePlate.R10).</summary>
    public static string ConvertToMercosul(string? value)
    {
        string s = Require("licensePlate.convertToMercosul", value);
        return FormatOf(s) switch
        {
            PlateFormat.Mercosul => s,
            PlateFormat.Legacy => s[..4] + (char)('A' + (s[4] - '0')) + s[5..],
            _ => throw NotAPlate("licensePlate.convertToMercosul", "licensePlate.R12"),
        };
    }

    /// <summary>Test data only: a generated plate can belong to a real vehicle.</summary>
    public static string Generate() => Generate(new GenerateOptions());

    /// <summary>Test data only: a generated plate can belong to a real vehicle. Each character is drawn uniformly from its class (licensePlate.R13).</summary>
    public static string Generate(GenerateOptions? options)
    {
        Options.Require(options, "licensePlate.generate");
        string pattern = options.PlateFormat == PlateFormat.Legacy ? LegacyPattern : MercosulPattern;
        string s = string.Concat(pattern.Select(c => Digits.RandomChars(1, c == 'L' ? Letters : Digits.Decimal, Digits.SystemRandom)));
        return options.Formatted ? Mask(s) : s;
    }

    /// <summary>The canonical form, or invalid_input naming the rule the value breaks (see <see cref="BrokenRule"/>).</summary>
    private static string Require(string function, string? value) =>
        Normalise.Canonical(value, ShapeOf) ?? throw new BrasilInterfaceException(
            ErrorKind.InvalidInput,
            function,
            BrokenRule(value),
            $"{function}: value has the wrong shape");

    /// <summary>
    /// The rule a plate breaks first, in the ts brokenRule order: a symbol anywhere (R2), then a character outside A-Z and 0-9
    /// (R3), else the length (R1). Only called when Canonical rejects the value, so the length is the one failure left.
    /// Letters are folded to upper case first (ASCII only).
    /// </summary>
    private static string BrokenRule(string? value)
    {
        if (Normalise.Bounded(value) is not { } trimmed)
        {
            return "licensePlate.R1";
        }

        Rune[] kept = trimmed.EnumerateRunes()
            .Where(r => r.Value is not ('-' or ' '))
            .Select(r => r.Value is >= 'a' and <= 'z' ? new Rune(r.Value - 32) : r)
            .ToArray();
        if (kept.Any(r => !(Rune.IsLetter(r) || Rune.IsNumber(r))))
        {
            return "licensePlate.R2";
        }

        if (kept.Any(r => r.Value > 127))
        {
            return "licensePlate.R3";
        }

        return "licensePlate.R1";
    }

    /// <summary>The format of a canonical plate (R4, R5), or null when it fits neither.</summary>
    private static PlateFormat? FormatOf(string s) =>
        Fits(s, MercosulPattern) ? PlateFormat.Mercosul : Fits(s, LegacyPattern) ? PlateFormat.Legacy : null;

    /// <summary>True when each position is in its class: L is A-Z, N is 0-9.</summary>
    private static bool Fits(string s, string pattern)
    {
        for (int i = 0; i < pattern.Length; i++)
        {
            bool ok = pattern[i] == 'L' ? s[i] is >= 'A' and <= 'Z' : s[i] is >= '0' and <= '9';
            if (!ok)
            {
                return false;
            }
        }

        return true;
    }

    /// <summary>The display mask of a canonical plate: AAA-1111 for legacy, the canonical form for Mercosul (R8).</summary>
    private static string Mask(string s) => FormatOf(s) == PlateFormat.Legacy ? s[..3] + "-" + s[3..] : s;

    private static BrasilInterfaceException NotAPlate(string function, string rule) =>
        new(ErrorKind.InvalidInput, function, rule, $"{function}: value is neither plate format");
}
