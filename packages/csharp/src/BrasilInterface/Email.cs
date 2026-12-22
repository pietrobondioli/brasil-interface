using System.Text.RegularExpressions;

namespace BrasilInterface;

/// <summary>
/// E-mail address as text: a local part, one @ and a domain. The rule is the WHATWG "valid e-mail address"
/// (email.R3 to R9). It checks the syntax only: no DNS, no mail server, no mailbox (email.R12).
/// </summary>
public static partial class Email
{
    /// <summary>True when the value matches the WHATWG production, after the 256-code-point cap and the trim (email.R1 to R9).</summary>
    public static bool IsValid(string? value) =>
        Normalise.Bounded(value) is { } trimmed && Syntax().IsMatch(trimmed);

    /// <summary>The WHATWG regular expression, as in its source. Linear time, so a long value cannot stall it.</summary>
    [GeneratedRegex(@"^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*\z", RegexOptions.NonBacktracking)]
    private static partial Regex Syntax();
}
