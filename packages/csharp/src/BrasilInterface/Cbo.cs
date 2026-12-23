using System.Text;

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

    /// <summary>The six digits, or null when the value breaks a rule.</summary>
    private static string? Digits(string? value)
    {
        if (Normalise.Bounded(value) is not { } t)
        {
            return null;
        }
        string bare = string.Concat(t.Split(' '));
        if (!NoSymbol(bare))
        {
            return null;
        }
        string six = string.Concat(bare.Split('-'));
        return six.Length == 6 && six.All(char.IsAsciiDigit) ? six : null;
    }

    private static string Require(string function, string? value) =>
        Digits(value) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");

    /// <summary>R2 when a character is neither a letter nor a number (the hyphen at index 4 aside), else R1.</summary>
    private static string RuleOf(string? value) =>
        Normalise.Bounded(value) is { } t && !NoSymbol(string.Concat(t.Split(' '))) ? "cbo.R2" : "cbo.R1";

    /// <summary>Whether every character is a letter or a number, or the hyphen at index 4.</summary>
    private static bool NoSymbol(string s)
    {
        int i = 0;
        foreach (Rune r in s.EnumerateRunes())
        {
            bool ok = r.Value == '-' ? i == HyphenAt : Rune.IsLetter(r) || Rune.IsNumber(r);
            if (!ok)
            {
                return false;
            }
            i++;
        }
        return true;
    }

    private static CboInfo? Find(string code) => Rows.Value.FirstOrDefault(r => r.Code == code);
}
