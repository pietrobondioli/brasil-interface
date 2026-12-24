using System.Linq;
using System.Text;

namespace BrasilInterface;

/// <summary>The rule each normalisation step breaks, in the order the steps are checked (C-NORM-3, C-NORM-4, C-NORM-7).</summary>
internal sealed record Steps(string Symbol, string Alphabet, string Length);

/// <summary>
/// What normalisation keeps of one identifier, and the alphabet it must match (C-NORM-2..6). An empty <c>Lengths</c>
/// allows any length. <c>Steps</c> names the rule of each step a wrong value breaks; without it every wrong value is <c>Rule</c>.
/// A shape that only ever asks <c>Canonical</c> never reads <c>Rule</c>, so it has none.
/// </summary>
internal sealed record Shape(string Separators, bool Upper, string Alphabet, int[] Lengths, string Rule = "", Steps? Steps = null);

internal static class Normalise
{
    private const int MaxCodePoints = 256; // C-NORM-8

    /// <summary>
    /// The canonical form of <paramref name="value"/>, or null when it is null, longer than 256 code
    /// points (counted before trim), or does not match the shape. Never throws.
    /// </summary>
    internal static string? Canonical(string? value, Shape shape)
    {
        if (Bounded(value) is not { } trimmed)
        {
            return null;
        }

        string s = Folded(trimmed, shape);
        if (shape.Lengths.Length > 0 && Array.IndexOf(shape.Lengths, CodePoints(s)) < 0)
        {
            return null;
        }

        return s.AsSpan().IndexOfAnyExcept(shape.Alphabet) < 0 ? s : null;
    }

    /// <summary>The length of a value in Unicode code points, which is what the shapes count (C-NORM-7).</summary>
    internal static int CodePoints(string s) => s.EnumerateRunes().Count();

    /// <summary>The trimmed value without the shape's separators, with ASCII letters upper-cased when the shape says so.</summary>
    internal static string Folded(string trimmed, Shape shape)
    {
        var sb = new StringBuilder(trimmed.Length);
        foreach (char c in trimmed)
        {
            if (!shape.Separators.AsSpan().Contains(c))
            {
                sb.Append(shape.Upper ? FoldAscii(c) : c);
            }
        }

        return sb.ToString();
    }

    /// <summary>The canonical form of <paramref name="value"/>, or invalid_input naming the rule it breaks (see <see cref="BrokenRule"/>).</summary>
    internal static string Require(string function, string? value, Shape shape) =>
        Canonical(value, shape) ?? throw Invalid(function, value, shape);

    /// <summary>The invalid_input error for a value of the wrong shape, naming the rule it breaks. For a domain that checks more than the shape.</summary>
    internal static BrasilInterfaceException Invalid(string function, string? value, Shape shape) => new(
        ErrorKind.InvalidInput,
        function,
        BrokenRule(value, shape),
        $"{function}: value has the wrong shape");

    /// <summary>
    /// The rule a value breaks (C-ERR-3), checked as C-NORM-3, C-NORM-4, then the length: a value that is not text or is over
    /// the cap gives the length rule; a character that is not an ASCII letter or digit (after the separators) gives the symbol
    /// rule; one outside the alphabet gives the alphabet rule; any other length gives the length rule, and the canonical length
    /// with a domain check left gives the shape's rule. Without steps, the shape's rule.
    /// </summary>
    internal static string BrokenRule(string? value, Shape shape)
    {
        if (shape.Steps is not { } steps)
        {
            return shape.Rule;
        }

        if (Bounded(value) is not { } trimmed)
        {
            return steps.Length;
        }

        string s = Folded(trimmed, shape);
        if (s.Any(c => !char.IsAsciiLetterOrDigit(c)))
        {
            return steps.Symbol;
        }

        if (s.AsSpan().IndexOfAnyExcept(shape.Alphabet) >= 0)
        {
            return steps.Alphabet;
        }

        // Only a domain check is left: a value of the canonical length breaks the shape's rule, any other length the length rule.
        return Array.IndexOf(shape.Lengths, CodePoints(s)) >= 0 ? shape.Rule : steps.Length;
    }

    /// <summary>The value without its C-NORM-2 spaces, or null when it is null or over 256 code points (C-NORM-8).</summary>
    internal static string? Bounded(string? value)
    {
        if (value is null)
        {
            return null;
        }

        if (value.Length > MaxCodePoints && value.EnumerateRunes().Count() > MaxCodePoints)
        {
            return null;
        }

        return Trim(value);
    }

    /// <summary>The table cell, or null when the cell is blank (an absent end date, DEC-245).</summary>
    internal static string? NullIfEmpty(string cell) => cell.Length == 0 ? null : cell;

    /// <summary>Without the C-NORM-2 spaces at its ends.</summary>
    internal static string Trim(string s)
    {
        int start = 0;
        int end = s.Length;
        while (start < end && IsWhiteSpace(s[start]))
        {
            start++;
        }

        while (end > start && IsWhiteSpace(s[end - 1]))
        {
            end--;
        }

        return s[start..end];
    }

    /// <summary>Trimmed, then each run of spaces becomes one U+0020.</summary>
    internal static string Collapse(string s)
    {
        var sb = new StringBuilder();
        foreach (char c in Trim(s))
        {
            if (!IsWhiteSpace(c))
            {
                sb.Append(c);
            }
            else if (sb[^1] != ' ')
            {
                sb.Append(' ');
            }
        }

        return sb.ToString();
    }

    /// <summary>The accented letters that fold, and the base letter of each group (C-NORM-10).</summary>
    private static readonly string[] Accents = ["áàâãäÁÀÂÃÄ", "çÇ", "éêÉÊ", "íÍ", "óôõÓÔÕ", "úüÚÜ"];
    private const string Bases = "aceiou";

    /// <summary>The form two names are compared in: one space between words, no accents, ASCII lower case (C-NORM-10).</summary>
    internal static string Fold(string name)
    {
        var sb = new StringBuilder();
        foreach (char c in Collapse(name))
        {
            char lower = c is >= 'A' and <= 'Z' ? (char)(c + 32) : c;
            sb.Append(BaseOf(lower));
        }

        return sb.ToString();
    }

    private static char BaseOf(char c)
    {
        for (int i = 0; i < Accents.Length; i++)
        {
            if (Accents[i].Contains(c, StringComparison.Ordinal))
            {
                return Bases[i];
            }
        }

        return c;
    }

    /// <summary>Unicode White_Space (C-NORM-2), written out so no platform trim is used.</summary>
    private static bool IsWhiteSpace(char c) =>
        c is (>= '\t' and <= '\r') or ' ' or '\u0085' or '\u00A0' or '\u1680'
            or (>= '\u2000' and <= '\u200A') or '\u2028' or '\u2029' or '\u202F' or '\u205F' or '\u3000';

    /// <summary>ASCII a-z to A-Z, nothing else (C-NORM-5).</summary>
    private static char FoldAscii(char c) => c is >= 'a' and <= 'z' ? (char)(c - 'a' + 'A') : c;
}
