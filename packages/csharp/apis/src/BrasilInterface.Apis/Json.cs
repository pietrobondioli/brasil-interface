using System.Globalization;
using System.Text.Json;

namespace BrasilInterface.Apis;

/// <summary>One JSON object of a reply. A field that is missing or has the wrong type is upstream (R12).</summary>
internal sealed class Item
{
    private const long MaxSafeInteger = 9_007_199_254_740_991;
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

    internal IReadOnlyList<string> Texts(string name) => ArrayOf(_fn, Field(name)).Select(e => TextOf(_fn, e)).ToList();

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
