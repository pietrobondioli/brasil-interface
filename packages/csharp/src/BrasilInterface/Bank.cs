namespace BrasilInterface;

/// <summary>One participant of the STR, as <see cref="Bank"/> returns it (bank.R8). A null <see cref="Code"/> means no clearing code.</summary>
public sealed record BankInfo(string Ispb, string ShortName, string? Code, bool ParticipatesInCompe, string MainAccess, string FullName, string StartDate);

/// <summary>The STR participants (bank.R1 to bank.R8): lookups by clearing code or ISPB, and the list in ISPB order.</summary>
public static class Bank
{
    private static readonly Shape CodeShape = new(" ", false, Digits.Decimal, [3], "bank.R2");
    private static readonly Shape IspbShape = new(" ", false, Digits.Decimal, [8], "bank.R2");

    private static readonly Lazy<IReadOnlyList<BankInfo>> Rows = new(() =>
        BankBanksData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(c => new BankInfo(c[0], c[1], c[2].Length == 0 ? null : c[2], c[3] == "Sim", c[4], c[5], c[6]))
            .ToList());

    /// <summary>The participant with this 3-digit clearing code, or null when there is none (C-NULL-1).</summary>
    public static BankInfo? GetByCode(string? code) =>
        Normalise.Canonical(code, CodeShape) is { } s ? Rows.Value.FirstOrDefault(r => r.Code == s) : null;

    /// <summary>The participant with this 8-digit ISPB, or null when there is none (C-NULL-1).</summary>
    public static BankInfo? GetByIspb(string? ispb) =>
        Normalise.Canonical(ispb, IspbShape) is { } s ? Rows.Value.FirstOrDefault(r => r.Ispb == s) : null;

    /// <summary>All 474 participants, in ascending ISPB order (bank.R7).</summary>
    public static IReadOnlyList<BankInfo> List() => Rows.Value;
}
