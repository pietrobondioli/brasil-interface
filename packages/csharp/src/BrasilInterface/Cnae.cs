using System.Linq;

namespace BrasilInterface;

/// <summary>Result of <see cref="Cnae.Get"/>: the seven-digit code and the description as served (cnae.R4).</summary>
public sealed record CnaeInfo(string Code, string Description);

/// <summary>CNAE subclass codes: the 1,332 codes of the table, the NNNN-N/NN mask (cnae.R1 to R6).</summary>
public static class Cnae
{
    private const string Symbols = "!\"#$%&'()*+,.:;<=>?@[\\]^_`{|}~"; // ASCII symbols but - and / (cnae.R6)
    private static readonly Shape ShapeOf = new(" ", false, "0123456789-/", [7, 9], "cnae.R1");

    private static readonly CnaeInfo[] Rows = CnaeCnaeData.Rows
        .Split('\n', StringSplitOptions.RemoveEmptyEntries)
        .Select(line => line.Split('|'))
        .Select(cells => new CnaeInfo(cells[0], cells[1]))
        .ToArray();

    /// <summary>True when the value is one of the 1,332 codes of the table (cnae.R2). Never throws.</summary>
    public static bool IsValid(string? value) => Get(value) is not null;

    /// <summary>The record of a code, or null when the value is not one of the 1,332 codes (C-NULL-1). Never throws.</summary>
    public static CnaeInfo? Get(string? value) =>
        Canonical(value) is { } code && Rows.FirstOrDefault(row => row.Code == code) is { } row ? row : null;

    /// <summary>The code as NNNN-N/NN (cnae.R5). Raises invalid_input for a value of the wrong shape.</summary>
    public static string Format(string? value) => Digits.Mask("dddd-d/dd", Require("cnae.format", value));

    /// <summary>The seven-digit canonical form (cnae.R3). Does not check the table. Raises invalid_input for a value of the wrong shape.</summary>
    public static string Parse(string? value) => Require("cnae.parse", value);

    /// <summary>Seven digits, or the printed NNNN-N/NN form, with spaces anywhere (cnae.R1, cnae.R3). Null otherwise.</summary>
    private static string? Canonical(string? value)
    {
        if (Normalise.Canonical(value, ShapeOf) is not { } s)
        {
            return null;
        }

        string digits = string.Concat(s.Where(c => c is >= '0' and <= '9'));
        bool printed = s.Length == 7 || (s[4] == '-' && s[6] == '/');
        return digits.Length == 7 && printed ? digits : null;
    }

    private static string Require(string function, string? value) =>
        Canonical(value) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");

    /// <summary>The rule a wrong value breaks, in the order of cnae.R6 (DEC-211): a symbol R3, another character R1, a hyphen or slash outside the printed form R3, the count R1.</summary>
    private static string RuleOf(string? value)
    {
        if (Normalise.Bounded(value) is not { } t)
        {
            return "cnae.R1";
        }

        string s = string.Concat(t.Where(c => c != ' '));
        if (s.Any(c => Symbols.AsSpan().Contains(c)))
        {
            return "cnae.R3";
        }

        if (s.Any(c => !(c is >= '0' and <= '9' or '-' or '/')))
        {
            return "cnae.R1";
        }

        return s.Any(c => c is '-' or '/') ? "cnae.R3" : "cnae.R1";
    }
}
