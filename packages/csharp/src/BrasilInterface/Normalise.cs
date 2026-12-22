using System.Linq;
using System.Text;

namespace BrasilInterface;

/// <summary>What normalisation keeps of one identifier, and the alphabet it must match (C-NORM-2..6).</summary>
internal sealed record Shape(string Separators, bool Upper, string Alphabet, int[] Lengths, string Rule);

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

        var sb = new StringBuilder(trimmed.Length);
        foreach (char c in trimmed)
        {
            if (!shape.Separators.AsSpan().Contains(c))
            {
                sb.Append(shape.Upper ? FoldAscii(c) : c);
            }
        }

        string s = sb.ToString();
        if (Array.IndexOf(shape.Lengths, s.Length) < 0)
        {
            return null;
        }

        return s.AsSpan().IndexOfAnyExcept(shape.Alphabet) < 0 ? s : null;
    }

    /// <summary>The canonical form, or invalid_input naming the function and the shape's rule.</summary>
    internal static string Require(string function, string? canonical, Shape shape) =>
        canonical ?? throw new BrasilInterfaceException(
            ErrorKind.InvalidInput,
            function,
            shape.Rule,
            $"{function}: value has the wrong shape");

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

    /// <summary>Unicode White_Space (C-NORM-2), written out so no platform trim is used.</summary>
    private static bool IsWhiteSpace(char c) =>
        c is (>= '\t' and <= '\r') or ' ' or '\u0085' or '\u00A0' or '\u1680'
            or (>= '\u2000' and <= '\u200A') or '\u2028' or '\u2029' or '\u202F' or '\u205F' or '\u3000';

    /// <summary>ASCII a-z to A-Z, nothing else (C-NORM-5).</summary>
    private static char FoldAscii(char c) => c is >= 'a' and <= 'z' ? (char)(c - 'a' + 'A') : c;
}
