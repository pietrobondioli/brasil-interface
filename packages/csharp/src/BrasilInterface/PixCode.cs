using System.Globalization;
using System.Linq;
using System.Text;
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
    private const int CrcLength = 4;

    private static readonly Regex Printable = new(@"\A[ -~]+\z", RegexOptions.CultureInvariant);
    private static readonly Regex Amount = new(@"\A(?=.{1,13}\z)(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?\z", RegexOptions.CultureInvariant);

    /// <summary>What each root field must match when it is there (R6, R8, R10, R23 to R27).</summary>
    private static readonly (string Id, Regex Rule)[] Root =
    [
        ("00", new(@"\A01\z", RegexOptions.CultureInvariant)),
        ("01", new(@"\A.{2}\z", RegexOptions.CultureInvariant)),
        ("52", new(@"\A[0-9]{4}\z", RegexOptions.CultureInvariant)),
        ("53", new(@"\A986\z", RegexOptions.CultureInvariant)),
        ("54", Amount),
        ("58", new(@"\ABR\z", RegexOptions.CultureInvariant)),
        ("59", new(@"\A.{1,25}\z", RegexOptions.CultureInvariant)),
        ("60", new(@"\A.{1,15}\z", RegexOptions.CultureInvariant)),
        ("61", new(@"\A.", RegexOptions.CultureInvariant)),
        ("62", new(@"\A.{0,29}\z", RegexOptions.CultureInvariant)),
        ("63", new(@"\A[0-9A-F]{4}\z", RegexOptions.CultureInvariant)),
    ];

    /// <summary>The root fields that must be there (R7).</summary>
    private static readonly string[] Required = ["00", "52", "53", "58", "59", "60", "62"];

    /// <summary>What each field of the Pix template must match when it is there (R14, R15, R17).</summary>
    private static readonly (string Id, Regex Rule)[] Pix =
    [
        ("01", new(@"\A.{1,77}\z", RegexOptions.CultureInvariant)),
        ("02", new(@"\A.{1,72}\z", RegexOptions.CultureInvariant)),
        ("25", new(@"\A(?![A-Za-z][A-Za-z0-9+.-]*://).{1,77}\z", RegexOptions.CultureInvariant)),
    ];

    /// <summary>What each field of build must match (R20 to R22, R24, R25, R33, R34).</summary>
    private static readonly Regex[] InputRules =
    [
        new(@"\A[!-~]{1,77}\z", RegexOptions.CultureInvariant), // pixKey
        new(@"\A[ -~]{1,25}\z", RegexOptions.CultureInvariant), // merchantName
        new(@"\A[ -~]{1,15}\z", RegexOptions.CultureInvariant), // merchantCity
        Amount,
        new(@"\A(?:\*{3}|[A-Za-z0-9]{1,25})\z", RegexOptions.CultureInvariant), // txid
        new(@"\A[ -~]{1,72}\z", RegexOptions.CultureInvariant), // description
    ];

    /// <summary>One field: its ID, and its value.</summary>
    private sealed record Field(string Id, string Value);

    /// <summary>A payload that passed every shape rule, and whether its CRC matches (R30).</summary>
    private sealed record Reading(PixCodeInfo Info, bool CrcOk);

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

    private static string? Get(List<Field>? fields, string id) => fields?.FirstOrDefault(f => f.Id == id)?.Value;

    /// <summary>The fields of a payload or template in order; null on a bad layout or a repeated ID.</summary>
    private static List<Field>? FieldsOf(string text)
    {
        var fields = new List<Field>();
        int at = 0;
        while (at < text.Length)
        {
            int start = at + 4;
            if (start > text.Length || text.AsSpan(at, 4).IndexOfAnyExceptInRange('0', '9') >= 0)
            {
                return null;
            }

            string id = text.Substring(at, 2);
            at = start + int.Parse(text.AsSpan(at + 2, 2), CultureInfo.InvariantCulture);
            if (at > text.Length || fields.Any(f => f.Id == id))
            {
                return null;
            }

            fields.Add(new Field(id, text.Substring(start, at - start)));
        }

        return fields;
    }

    /// <summary>Every field the rules name matches its rule, when it is there.</summary>
    private static bool FieldsMatch(List<Field> fields, (string Id, Regex Rule)[] rules) =>
        rules.All(r => Get(fields, r.Id) is not { } value || r.Rule.IsMatch(value));

    /// <summary>The one Pix template among fields 26 to 51 (R11, R12), or null. Every one of them needs a GUI.</summary>
    private static List<Field>? PixTemplate(List<Field> root)
    {
        List<List<Field>?> templates = root
            .Where(f => string.CompareOrdinal(f.Id, "26") >= 0 && string.CompareOrdinal(f.Id, "51") <= 0)
            .Select(f => FieldsOf(f.Value))
            .ToList();
        if (templates.Any(t => Get(t, "00") is null))
        {
            return null;
        }

        var pix = templates.Where(t => string.Equals(Get(t, "00"), Gui, StringComparison.OrdinalIgnoreCase)).ToList();
        return pix.Count == 1 ? pix[0] : null;
    }

    /// <summary>Reads a payload, or null when a shape rule fails (R1 to R29, R35).</summary>
    private static Reading? Read(string? value)
    {
        string text = Normalise.Trim(value ?? "");
        if (text.Length > MaxChars || !Printable.IsMatch(text))
        {
            return null;
        }

        List<Field>? root = FieldsOf(text);
        if (root is null
            || root[^1].Id != "63"
            || Required.Any(id => Get(root, id) is null)
            || !FieldsMatch(root, Root))
        {
            return null;
        }

        string? txid = Get(FieldsOf(Get(root, "62")!), "05");
        List<Field>? pix = PixTemplate(root);
        if (string.IsNullOrEmpty(txid) || pix is null || (Get(pix, "01") is null && Get(pix, "25") is null) || !FieldsMatch(pix, Pix))
        {
            return null;
        }

        var info = new PixCodeInfo(
            Get(pix, "01"),
            Get(pix, "25"),
            Get(pix, "02"),
            Get(root, "54"),
            txid,
            Get(root, "59")!,
            Get(root, "60")!);
        return new Reading(info, Crc16(text[..^CrcLength]) == text[^CrcLength..]);
    }

    /// <summary>The field of build is wrong (R34).</summary>
    private static BrasilInterfaceException BadField(string field) =>
        BrasilInterfaceException.BadArgument("pixCode.build", field, "pixCode.R34", $"bad {field}");

    /// <summary>True when the value is a valid static Pix code with its CRC right.</summary>
    public static bool IsValid(string? value) => Read(value)?.CrcOk == true;

    /// <summary>The fields of a static Pix code.</summary>
    public static PixCodeInfo GetInfo(string? value)
    {
        const string fn = "pixCode.getInfo";
        Reading reading = Read(value) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, fn, "pixCode.R3", $"{fn}: value is not a Pix code");
        if (!reading.CrcOk)
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidCheckDigit, fn, "pixCode.R30", $"{fn}: the CRC does not match");
        }

        return reading.Info;
    }

    /// <summary>A static code (R31, R32). Nothing is trimmed, cut or changed (R34).</summary>
    public static string Build(PixCodeInput? fields)
    {
        if (fields is null)
        {
            throw BadField("fields");
        }

        string?[] values = [fields.PixKey, fields.MerchantName, fields.MerchantCity, fields.Amount, fields.Txid, fields.Description];
        string[] names = ["pixKey", "merchantName", "merchantCity", "amount", "txid", "description"];
        for (int i = 0; i < names.Length; i++)
        {
            bool optional = i is >= 3 and <= 5;
            if (!(values[i] is null && optional || values[i] is { } v && InputRules[i].IsMatch(v)))
            {
                throw BadField(names[i]);
            }
        }

        string pix = Tlv("00", Gui) + Tlv("01", fields.PixKey) + (fields.Description is null ? "" : Tlv("02", fields.Description));
        if (pix.Length > MaxTemplate)
        {
            throw BadField("description");
        }

        string body = string.Concat(
            Tlv("00", "01"),
            Tlv("26", pix),
            Tlv("52", "0000"),
            Tlv("53", "986"),
            fields.Amount is null ? "" : Tlv("54", fields.Amount),
            Tlv("58", "BR"),
            Tlv("59", fields.MerchantName!),
            Tlv("60", fields.MerchantCity!),
            Tlv("62", Tlv("05", fields.Txid ?? NoTxid)),
            "6304");
        return body + Crc16(body);
    }
}
