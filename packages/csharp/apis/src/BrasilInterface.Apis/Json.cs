using System.Globalization;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace BrasilInterface.Apis;

/// <summary>One JSON object of a reply. A field that is missing or has the wrong type is upstream (R12).</summary>
internal sealed class Item
{
    private const long MaxSafeInteger = 9_007_199_254_740_991;
    private static readonly Regex ShortDecimal = new(@"\A-?[0-9]+(?:\.[0-9]+)?\z", RegexOptions.CultureInvariant);
    private static readonly Regex CountText = new(@"\A[0-9]{1,16}\z", RegexOptions.CultureInvariant);
    private readonly string _fn;
    private readonly JsonElement _object;

    internal Item(string fn, JsonElement? value)
    {
        _fn = fn;
        _object = value is { ValueKind: JsonValueKind.Object } v ? v : throw Mismatch(fn);
    }

    /// <summary>A field of this object as an object, or upstream.</summary>
    internal Item Obj(string name) => new(_fn, Field(name));

    internal string Text(string name) => TextOf(_fn, Field(name));

    /// <summary>A text that is exactly count digits once the characters of drop are removed, or upstream (brasilApi.R4, R12).</summary>
    internal string Digits(string name, int count, string drop = "")
    {
        string text = string.Concat(Text(name).Where(c => !drop.Contains(c, StringComparison.Ordinal)));
        return text.Length == count && text.All(c => c is >= '0' and <= '9') ? text : throw Mismatch(_fn);
    }

    internal IReadOnlyList<string> Texts(string name) => ArrayOf(_fn, Field(name)).Select(e => TextOf(_fn, e)).ToList();

    /// <summary>The objects of an array field.</summary>
    internal IEnumerable<Item> Items(string name) => ArrayOf(_fn, Field(name)).Select(e => new Item(_fn, e));

    /// <summary>A text, or null when the reply sends null.</summary>
    internal string? OptText(string name)
    {
        JsonElement value = Field(name);
        return value.ValueKind == JsonValueKind.Null ? null : TextOf(_fn, value);
    }

    /// <summary>A count (bcbFocus.R3): a whole number from 0 to 2^53 - 1, from its decimal text (118.0 is 118), or null when the reply sends null.</summary>
    internal long? OptCount(string name)
    {
        if (Field(name).ValueKind == JsonValueKind.Null)
        {
            return null;
        }

        string text = DecimalText(name);
        if (!CountText.IsMatch(text) || long.Parse(text, CultureInfo.InvariantCulture) > MaxSafeInteger)
        {
            throw Mismatch(_fn);
        }

        return long.Parse(text, CultureInfo.InvariantCulture);
    }

    /// <summary>A whole number, or null when the reply sends null. A number outside the safe integers is upstream.</summary>
    internal long? OptInt(string name)
    {
        JsonElement value = Field(name);
        if (value.ValueKind == JsonValueKind.Null)
        {
            return null;
        }

        if (value.ValueKind != JsonValueKind.Number || !value.TryGetInt64(out long n) || n is < -MaxSafeInteger or > MaxSafeInteger)
        {
            throw Mismatch(_fn);
        }

        return n;
    }

    /// <summary>A JSON number in its short decimal form, with no exponent: 13.75 gives "13.75" and 13.0 gives "13" (brasilApi.R18). The digits are the reply's own text. Anything else is upstream.</summary>
    internal string DecimalText(string name)
    {
        JsonElement value = Field(name);
        string text = value.ValueKind == JsonValueKind.Number ? value.GetRawText() : string.Empty;
        if (!ShortDecimal.IsMatch(text))
        {
            throw Mismatch(_fn);
        }

        return text.Contains('.', StringComparison.Ordinal) ? text.TrimEnd('0').TrimEnd('.') : text;
    }

    /// <summary>The DecimalText of a field, or null when the reply sends null (bcbFocus.R3).</summary>
    internal string? OptDecimalText(string name) =>
        Field(name).ValueKind == JsonValueKind.Null ? null : DecimalText(name);

    /// <summary>The id, as text. The API writes it as a number or as text.</summary>
    internal string Id()
    {
        JsonElement id = Field("id");
        return id.ValueKind == JsonValueKind.Number && id.TryGetInt64(out long n) && Math.Abs(n) <= MaxSafeInteger
            ? n.ToString(CultureInfo.InvariantCulture)
            : TextOf(_fn, id);
    }

    /// <summary>A field of this object; a missing one is upstream.</summary>
    private JsonElement Field(string name) =>
        _object.TryGetProperty(name, out JsonElement value) ? value : throw Mismatch(_fn);

    internal static IEnumerable<JsonElement> ArrayOf(string fn, JsonElement? value) =>
        value is { ValueKind: JsonValueKind.Array } array ? array.EnumerateArray() : throw Mismatch(fn);

    internal static string TextOf(string fn, JsonElement value) =>
        value.ValueKind == JsonValueKind.String ? value.GetString()! : throw Mismatch(fn);

    /// <summary>A reply body outside the shape the rules give.</summary>
    internal static BrasilInterfaceApiException Mismatch(string fn) =>
        new(ApiErrorKind.Upstream, fn, "C-ERR-2", $"{fn}: the reply has an unknown shape");
}
