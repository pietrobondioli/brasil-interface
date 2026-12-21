using System.Linq;
using System.Text;

namespace BrasilInterface;

/// <summary>What normalisation keeps of one identifier, and the alphabet it must match (C-NORM-2..6).</summary>
internal sealed record Shape(string Separators, bool Upper, string Alphabet, int[] Lengths);

internal static class Normalise
{
    private const int MaxCodePoints = 256; // C-NORM-8

    /// <summary>
    /// The canonical form of <paramref name="value"/>, or null when it is null, longer than 256 code
    /// points (counted before trim), or does not match the shape. Never throws.
    /// </summary>
    internal static string? Canonical(string? value, Shape shape)
    {
        if (value is null)
        {
            return null;
        }

        if (value.Length > MaxCodePoints && value.EnumerateRunes().Count() > MaxCodePoints)
        {
            return null;
        }

        int start = 0;
        int end = value.Length;
        while (start < end && IsWhiteSpace(value[start]))
        {
            start++;
        }

        while (end > start && IsWhiteSpace(value[end - 1]))
        {
            end--;
        }

        var sb = new StringBuilder(end - start);
        for (int i = start; i < end; i++)
        {
            char c = value[i];
            if (shape.Separators.AsSpan().Contains(c))
            {
                continue;
            }

            sb.Append(shape.Upper ? FoldAscii(c) : c);
        }

        string s = sb.ToString();
        if (Array.IndexOf(shape.Lengths, s.Length) < 0)
        {
            return null;
        }

        return s.AsSpan().IndexOfAnyExcept(shape.Alphabet) < 0 ? s : null;
    }

    /// <summary>The canonical form, or invalid_input naming the function.</summary>
    internal static string Require(string function, string? canonical) =>
        canonical ?? throw new BrasilInterfaceException(
            ErrorKind.InvalidInput,
            function,
            $"{function}: value has the wrong shape");

    /// <summary>Unicode White_Space (C-NORM-2), written out so no platform trim is used.</summary>
    private static bool IsWhiteSpace(char c) =>
        c is (>= '\t' and <= '\r') or ' ' or '\u0085' or '\u00A0' or '\u1680'
            or (>= '\u2000' and <= '\u200A') or '\u2028' or '\u2029' or '\u202F' or '\u205F' or '\u3000';

    /// <summary>ASCII a-z to A-Z, nothing else (C-NORM-5).</summary>
    private static char FoldAscii(char c) => c is >= 'a' and <= 'z' ? (char)(c - 'a' + 'A') : c;
}
