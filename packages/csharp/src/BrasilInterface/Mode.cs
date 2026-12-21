namespace BrasilInterface;

/// <summary>Strict or permissive check (conventions C-MODE-1).</summary>
public enum Mode
{
    /// <summary>The default: also accepts the check-digit exception of SP and MG.</summary>
    Permissive,
    /// <summary>Applies the check-digit rule without the exception.</summary>
    Strict,
}
