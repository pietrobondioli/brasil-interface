using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;

namespace BrasilInterface;

/// <summary>Fields of a static Pix code for <see cref="PixCode.Build(PixCodeInput?)"/>. Optional fields may be null.</summary>
public sealed record PixCodeInput
{
    /// <summary>The Pix key, as registered.</summary>
    public required string PixKey { get; init; }

    /// <summary>The payee name.</summary>
    public required string MerchantName { get; init; }

    /// <summary>The payee city.</summary>
    public required string MerchantCity { get; init; }

    /// <summary>The amount as text with a dot before the cents; null for no amount.</summary>
    public string? Amount { get; init; }

    /// <summary>The transaction id; null when there is none.</summary>
    public string? Txid { get; init; }

    /// <summary>A free description; null when there is none.</summary>
    public string? Description { get; init; }
}

/// <summary>Result of <see cref="PixCode.GetInfo(string?)"/>.</summary>
public sealed record PixCodeInfo(
    string? PixKey,
    string? Url,
    string? Description,
    string? Amount,
    string Txid,
    string MerchantName,
    string MerchantCity);

/// <summary>Static Pix codes (EMV QR, BR Code): the root fields, the Pix template and the CRC (pixCode.R1 to R35).</summary>
public static class PixCode
{
    private const int MaxChars = 512; // R1, instead of the 256 of C-NORM-8
    private const string Gui = "br.gov.bcb.pix";
    private const string NoTxid = "***";
    private const int MaxTemplate = 99; // R16: a length has two digits
    private const int MaxAdditional = 29; // R18: the additional data field (62)
    private const int CrcLength = 4;

    private static readonly Regex Printable = Rx(@"\A[ -~]*\z");
    private static readonly Regex FieldHead = Rx(@"\A[0-9]{4}\z");
    private static readonly Regex AmountForm = Rx(@"\A(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?\z");
    private static readonly Regex AmountNumber = Rx(@"\A[+-]?[0-9]+(?:\.[0-9]+)?\z");
    private static readonly Regex CrcForm = Rx(@"\A[0-9A-Fa-f]{4}\z");

    /// <summary>The root fields that must be there (R7).</summary>
    private static readonly string[] Required = ["00", "52", "53", "58", "59", "60", "62", "63"];

    /// <summary>What each root field must match when it is there (R23 to R27).</summary>
    private static readonly Check[] RootChecks =
    [
        new("52", Rx(@"\A[0-9]{4}\z"), "pixCode.R23"),
        new("53", Rx(@"\A986\z"), "pixCode.R23"),
        new("58", Rx(@"\ABR\z"), "pixCode.R23"),
        new("59", Rx(@"\A.{1,25}\z"), "pixCode.R24"),
        new("60", Rx(@"\A.{1,15}\z"), "pixCode.R25"),
        new("61", Rx(@"\A.+\z"), "pixCode.R26"),
        new("01", Rx(@"\A.{2}\z"), "pixCode.R27"),
    ];

    /// <summary>What each field of the Pix template must match when it is there (R14, R15, R17).</summary>
    private static readonly Check[] PixChecks =
    [
        new("01", Rx(@"\A.{1,77}\z"), "pixCode.R14"),
        new("02", Rx(@"\A.{1,72}\z"), "pixCode.R15"),
        new("25", Rx(@"\A(?![A-Za-z][A-Za-z0-9+.-]*://).{1,77}\z"), "pixCode.R17"),
    ];

    /// <summary>The fields of build, in the order they are checked (R20, R24, R25, R33, R34): the name, its pattern and its rule.</summary>
    private static readonly Check[] InputChecks =
    [
        new("pixKey", Rx(@"\A[!-~]{1,77}\z"), "pixCode.R33"),
        new("merchantName", Rx(@"\A[ -~]{1,25}\z"), "pixCode.R24"),
        new("merchantCity", Rx(@"\A[ -~]{1,15}\z"), "pixCode.R25"),
        new("amount", null, ""),
        new("txid", Rx(@"\A(?:\*{3}|[A-Za-z0-9]{1,25})\z"), "pixCode.R20"),
        new("description", Rx(@"\A[ -~]{1,72}\z"), "pixCode.R15"),
    ];

    /// <summary>A root or template field that must match a rule when it is there.</summary>
    private sealed record Check(string Id, Regex? Pattern, string Rule);

    /// <summary>CRC-16/CCITT-FALSE of ASCII text, as four upper-case hex digits (R9).</summary>
    private static string Crc16(string text)
    {
        int crc = 0xFFFF;
        foreach (char c in text)
        {
            crc ^= c << 8;
            for (int bit = 0; bit < 8; bit++)
            {
                crc = (crc << 1) ^ (crc >= 0x8000 ? 0x11021 : 0);
            }
        }

        return crc.ToString("X4", CultureInfo.InvariantCulture);
    }

    /// <summary>One field: ID, two-digit length, value (R3).</summary>
    private static string Tlv(string id, string value) =>
        id + value.Length.ToString("00", CultureInfo.InvariantCulture) + value;

    /// <summary>The fields of a payload or template in order, a repeated ID kept; null on a bad layout (R3).</summary>
    private static List<(string Id, string Value)>? FieldsOf(string text)
    {
        var fields = new List<(string Id, string Value)>();
        int at = 0;
        while (at < text.Length)
        {
            if (at + 4 > text.Length || !FieldHead.IsMatch(text.AsSpan(at, 4)))
            {
                return null;
            }

            int end = at + 4 + int.Parse(text.AsSpan(at + 2, 2), CultureInfo.InvariantCulture);
            if (end > text.Length)
            {
                return null;
            }

            fields.Add((text.Substring(at, 2), text.Substring(at + 4, end - at - 4)));
            at = end;
        }

        return fields;
    }

    /// <summary>The fields as a map: the last of a repeated ID, as Python's dict(fields) gives.</summary>
    private static Dictionary<string, string> MapOf(List<(string Id, string Value)> fields)
    {
        var map = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach ((string id, string value) in fields)
        {
            map[id] = value;
        }

        return map;
    }

    /// <summary>The rule of the first field that is there and does not match, or null.</summary>
    private static string? FirstMismatch(Dictionary<string, string> fields, Check[] checks) =>
        checks.FirstOrDefault(c => fields.TryGetValue(c.Id, out string? value) && !c.Pattern!.IsMatch(value))?.Rule;

    /// <summary>The rule an amount breaks: R21 for the form, R22 for a number written with a sign or too long; null when it is right.</summary>
    private static string? AmountRule(string amount)
    {
        if (AmountForm.IsMatch(amount))
        {
            return null;
        }

        return amount.Length <= 13 && AmountNumber.IsMatch(amount) ? "pixCode.R22" : "pixCode.R21";
    }

    /// <summary>The rule the root fields break (R5 to R10), or null.</summary>
    private static string? RootRule(List<(string Id, string Value)> fields, Dictionary<string, string> root, Dictionary<string, string> sub)
    {
        if (root.Count != fields.Count)
        {
            return "pixCode.R5";
        }

        if (root.GetValueOrDefault("00", "01") != "01")
        {
            return "pixCode.R6";
        }

        if (Required.Any(id => !root.ContainsKey(id)) || !sub.ContainsKey("05"))
        {
            return "pixCode.R7";
        }

        if (fields[^1].Id != "63")
        {
            return "pixCode.R8";
        }

        if (!CrcForm.IsMatch(root["63"]))
        {
            return "pixCode.R9";
        }

        return string.Equals(root["63"], root["63"].ToUpperInvariant(), StringComparison.Ordinal) ? null : "pixCode.R10";
    }

    /// <summary>The rule the Pix templates break (R11 to R13, then the fields of the template), or null.</summary>
    private static string? PixRule(List<Dictionary<string, string>> templates, List<Dictionary<string, string>> pix)
    {
        if (pix.Count == 0 || templates.Any(t => !t.ContainsKey("00")))
        {
            return "pixCode.R11";
        }

        if (pix.Count > 1)
        {
            return "pixCode.R12";
        }

        if (!pix[0].ContainsKey("01") && !pix[0].ContainsKey("25"))
        {
            return "pixCode.R13";
        }

        return FirstMismatch(pix[0], PixChecks);
    }

    /// <summary>The rule the values of the root fields break (R18, R21 to R27), or null.</summary>
    private static string? RootValuesRule(Dictionary<string, string> root, string txid)
    {
        if (txid.Length == 0 || root["62"].Length > MaxAdditional)
        {
            return "pixCode.R18";
        }

        string? amount = root.TryGetValue("54", out string? value) ? AmountRule(value) : null;
        return amount ?? FirstMismatch(root, RootChecks);
    }

    /// <summary>
    /// What a payload says, or the first rule it breaks (R1 to R29, R35), checked in the order of the Python reference.
    /// Exactly one of the two results is set.
    /// </summary>
    private static (string? Rule, PixCodeInfo? Info) Read(string? value)
    {
        if (value is null)
        {
            return ("pixCode.R1", null);
        }

        string text = Normalise.Trim(value);
        if (text.EnumerateRunes().Count() > MaxChars)
        {
            return ("pixCode.R1", null);
        }

        if (!Printable.IsMatch(text))
        {
            return ("pixCode.R2", null);
        }

        if (FieldsOf(text) is not { } fields)
        {
            return ("pixCode.R3", null);
        }

        var nested = new Dictionary<string, List<(string Id, string Value)>>(StringComparer.Ordinal);
        foreach ((string id, string field) in fields)
        {
            if (string.CompareOrdinal(id, "26") >= 0 && string.CompareOrdinal(id, "51") <= 0 || id == "62")
            {
                if (FieldsOf(field) is not { } template)
                {
                    return ("pixCode.R4", null);
                }

                nested[id] = template;
            }
        }

        Dictionary<string, string> root = MapOf(fields);
        Dictionary<string, string> sub = nested.TryGetValue("62", out var additional) ? MapOf(additional) : new Dictionary<string, string>();
        var templates = nested.Where(pair => pair.Key != "62").Select(pair => MapOf(pair.Value)).ToList();
        var pix = templates.Where(t => string.Equals(t.GetValueOrDefault("00", string.Empty), Gui, StringComparison.OrdinalIgnoreCase)).ToList();
        string? rule = RootRule(fields, root, sub)
            ?? PixRule(templates, pix)
            ?? RootValuesRule(root, sub["05"]);
        if (rule is null && nested.Values.Any(template => MapOf(template).Count != template.Count))
        {
            rule = "pixCode.R35";
        }

        if (rule is not null)
        {
            return (rule, null);
        }

        return (null, new PixCodeInfo(
            Optional(pix[0], "01"),
            Optional(pix[0], "25"),
            Optional(pix[0], "02"),
            Optional(root, "54"),
            sub["05"],
            root["59"],
            root["60"]));
    }

    private static string? Optional(Dictionary<string, string> map, string id) => map.TryGetValue(id, out string? value) ? value : null;

    /// <summary>True when the last four characters are the CRC of the rest (R9).</summary>
    private static bool CrcOk(string value)
    {
        string text = Normalise.Trim(value);
        return Crc16(text[..^CrcLength]) == text[^CrcLength..];
    }

    private static Regex Rx(string pattern) => new(pattern, RegexOptions.CultureInvariant);

    /// <summary>The field of build is wrong (R34, or the rule the field breaks), named by its argument (C-ERR-3).</summary>
    private static BrasilInterfaceException BadField(string field, string rule = "pixCode.R34") =>
        BrasilInterfaceException.BadArgument("pixCode.build", field, rule, $"bad {field}");

    /// <summary>The rule a field of build breaks, or null. A missing required field is R34; an optional one may be null.</summary>
    private static string? FieldRule(Check check, int index, string? value)
    {
        if (value is null)
        {
            return index >= 3 ? null : "pixCode.R34";
        }

        if (check.Pattern is null)
        {
            return AmountRule(value);
        }

        if (check.Id is "merchantName" or "merchantCity" or "description" && !Printable.IsMatch(value))
        {
            return "pixCode.R2";
        }

        return check.Pattern.IsMatch(value) ? null : check.Rule;
    }

    /// <summary>True when the value is a valid static Pix code with its CRC right.</summary>
    public static bool IsValid(string? value) => Read(value) is (null, not null) && CrcOk(value!);

    /// <summary>The fields of a static Pix code (R1 to R35). A wrong CRC is invalid_check_digit with R9.</summary>
    public static PixCodeInfo GetInfo(string? value)
    {
        const string fn = "pixCode.getInfo";
        (string? rule, PixCodeInfo? info) = Read(value);
        if (rule is not null)
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, fn, rule, $"{fn}: value is not a Pix code");
        }

        if (!CrcOk(value!))
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidCheckDigit, fn, "pixCode.R9", $"{fn}: the CRC does not match");
        }

        return info!;
    }

    /// <summary>A static code (R31, R32). Nothing is trimmed, cut or changed (R34).</summary>
    public static string Build(PixCodeInput? fields)
    {
        if (fields is null)
        {
            throw BadField("fields");
        }

        string?[] values = [fields.PixKey, fields.MerchantName, fields.MerchantCity, fields.Amount, fields.Txid, fields.Description];
        for (int i = 0; i < InputChecks.Length; i++)
        {
            if (FieldRule(InputChecks[i], i, values[i]) is { } rule)
            {
                throw BadField(InputChecks[i].Id, rule);
            }
        }

        string pix = Tlv("00", Gui) + Tlv("01", fields.PixKey) + (fields.Description is null ? string.Empty : Tlv("02", fields.Description));
        if (pix.Length > MaxTemplate)
        {
            throw BadField("description", "pixCode.R16");
        }

        string body = string.Concat(
            Tlv("00", "01"),
            Tlv("26", pix),
            Tlv("52", "0000"),
            Tlv("53", "986"),
            fields.Amount is null ? string.Empty : Tlv("54", fields.Amount),
            Tlv("58", "BR"),
            Tlv("59", fields.MerchantName),
            Tlv("60", fields.MerchantCity),
            Tlv("62", Tlv("05", fields.Txid ?? NoTxid)),
            "6304");
        return body + Crc16(body);
    }
}
