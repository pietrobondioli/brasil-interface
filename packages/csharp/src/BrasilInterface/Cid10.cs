namespace BrasilInterface;

/// <summary>Result of <see cref="Cid10.Get"/>. A flag is null when the source leaves it empty.</summary>
public sealed record Cid10Info(string Code, string Description, string? Classif, string? RestrSexo, string? CausaObito);

/// <summary>A CID-10 code of the list, 3 or 4 characters (cid10.R1 to cid10.R6).</summary>
public static class Cid10
{
    private static readonly Shape ShapeOf = new(". ", true, Digits.AlnumUpper, [3, 4], "cid10.R1");

    private static readonly Lazy<IReadOnlyList<Cid10Info>> Rows = new(() =>
        Cid10Cid10Data.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(c => new Cid10Info(c[0], c[1], Empty(c[2]), Empty(c[3]), Empty(c[4])))
            .ToList());

    /// <summary>Whether the value is a code of the CID-10 list (cid10.R1 to R3). Never throws for the value.</summary>
    public static bool IsValid(string? value) => Canonical(value) is { } s && Find(s) is not null;

    /// <summary>AAA.D for four characters and AAA for three. No list check (cid10.R1, R2).</summary>
    public static string Format(string? value)
    {
        string s = Require("cid10.format", value);
        return s.Length == 4 ? s[..3] + "." + s[3..] : s;
    }

    /// <summary>The canonical form, AAA or AAAD, with no dot. No list check.</summary>
    public static string Parse(string? value) => Require("cid10.parse", value);

    /// <summary>The record of a code in the list, or null when there is none (C-NULL-1).</summary>
    public static Cid10Info? Get(string? value) => Canonical(value) is { } s ? Find(s) : null;

    /// <summary>The canonical code: a letter, then 2 or 3 digits. The shape has checked the alphabet, so a letter is any character above the digits.</summary>
    private static string? Canonical(string? value) =>
        Normalise.Canonical(value, ShapeOf) is { } s && s[0] >= 'A' && s.AsSpan(1).IndexOfAnyExcept(Digits.DecimalChars) < 0
            ? s
            : null;

    private static string Require(string function, string? value) =>
        Canonical(value) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");

    /// <summary>R2 when a character is neither a letter nor a number (a separator aside), else R1 (the alphabet or the length).</summary>
    private static string RuleOf(string? value) =>
        Normalise.Bounded(value) is { } t && t.Any(c => c is not (' ' or '.') && !char.IsLetter(c) && !char.IsNumber(c))
            ? "cid10.R2"
            : "cid10.R1";

    private static Cid10Info? Find(string code) => Rows.Value.FirstOrDefault(r => r.Code == code);

    private static string? Empty(string cell) => cell.Length == 0 ? null : cell;
}
