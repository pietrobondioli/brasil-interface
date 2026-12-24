namespace BrasilInterface;

/// <summary>Result of <see cref="Cbo.Get"/>. The title is as the MTE prints it.</summary>
public sealed record CboInfo(string Code, string Title);

/// <summary>A CBO 2002 occupation code, six digits or NNNN-NN, looked up in the MTE list (cbo.R1 to cbo.R3).</summary>
public static class Cbo
{
    /// <summary>The printed form NNNN-NN has its hyphen here (cbo.R2, DEC-122).</summary>
    private const int HyphenAt = 4;

    private static readonly Lazy<IReadOnlyList<CboInfo>> Rows = new(() =>
        CboCboData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(c => new CboInfo(c[0], c[1]))
            .ToList());

    /// <summary>Whether the value is one of the 2,694 codes of the list. Never throws for the value.</summary>
    public static bool IsValid(string? value) => Digits(value) is { } s && Find(s) is not null;

    /// <summary>NNNN-NN, the printed form. No list check (cbo.R1, R2).</summary>
    public static string Format(string? value)
    {
        string s = Require("cbo.format", value);
        return s[..HyphenAt] + "-" + s[HyphenAt..];
    }

    /// <summary>The six digits, with no hyphen. No list check (cbo.R1, R2).</summary>
    public static string Parse(string? value) => Require("cbo.parse", value);

    /// <summary>The record of a code in the list, or null when there is none (C-NULL-1).</summary>
    public static CboInfo? Get(string? value) => Digits(value) is { } s ? Find(s) : null;

    /// <summary>The six digits, or null when the value breaks a rule (see <see cref="RuleOf"/>).</summary>
    private static string? Digits(string? value)
    {
        if (Normalise.Bounded(value) is not { } t || HasSymbol(t))
        {
            return null;
        }

        string six = string.Concat(t.Where(c => c is not (' ' or '-')));
        return six.Length == 6 && six.All(char.IsAsciiDigit) ? six : null;
    }

    private static string Require(string function, string? value) =>
        Digits(value) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");

    /// <summary>R2 when a character is a symbol (the hyphen at index 4 aside), else R1 (a letter, the length, a null value).</summary>
    private static string RuleOf(string? value) =>
        Normalise.Bounded(value) is { } t && HasSymbol(t) ? "cbo.R2" : "cbo.R1";

    /// <summary>Whether a character, the spaces aside, is neither an ASCII letter or digit nor the hyphen at index 4.</summary>
    private static bool HasSymbol(string t)
    {
        string chars = t.Replace(" ", string.Empty, StringComparison.Ordinal);
        return chars.Where((c, i) => c == '-' ? i != HyphenAt : !char.IsAsciiLetterOrDigit(c)).Any();
    }

    private static CboInfo? Find(string code) => Rows.Value.FirstOrDefault(r => r.Code == code);
}
