using System.Linq;
using System.Text.Json;

namespace BrasilInterface.Eval;

/// <summary>Reads JSON arguments and options of one request (tools/conformance/PROTOCOL.md).</summary>
internal static class Args
{
    private static readonly JsonSerializerOptions RecordJson = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };

    internal static string? Str(JsonElement request, int index) =>
        request.GetProperty("args")[index].GetString();

    internal static long Whole(JsonElement request, int index) =>
        request.GetProperty("args")[index].GetInt64();

    /// <summary>A record argument, by its spec field names. A key the record does not have is invalid_argument (C-OPT-1).</summary>
    internal static T? Record<T>(JsonElement request, int index)
        where T : class
    {
        JsonElement value = request.GetProperty("args")[index];
        if (value.ValueKind == JsonValueKind.Null)
        {
            return null;
        }

        var known = typeof(T).GetProperties().Select(p => JsonNamingPolicy.CamelCase.ConvertName(p.Name)).ToHashSet();
        foreach (JsonProperty property in value.EnumerateObject())
        {
            if (!known.Contains(property.Name))
            {
                string fn = request.GetProperty("fn").GetString() ?? "";
                throw new BrasilInterfaceException(ErrorKind.InvalidArgument, fn, $"{fn}: unknown field {property.Name}", property.Name);
            }
        }

        return value.Deserialize<T>(RecordJson);
    }

    internal static bool Flag(JsonElement request, string name, bool fallback) =>
        Option(request, name) is { } value ? value.GetBoolean() : fallback;

    internal static string? Text(JsonElement request, string name) =>
        Option(request, name) is { } value ? value.GetString() : null;

    /// <summary>An enum option by its lowercase name. A value with no variant throws, which the runner reports as a crash.</summary>
    internal static T Choice<T>(JsonElement request, string name, string fallback)
        where T : struct, Enum
    {
        string text = Option(request, name) is { } value ? value.GetString() ?? "" : fallback;
        return Enum.TryParse(text, ignoreCase: true, out T result)
            ? result
            : throw new ArgumentException($"option {name} has no variant {text}");
    }

    /// <summary>The option, or null when the request has none. A null options object counts as none.</summary>
    private static JsonElement? Option(JsonElement request, string name) =>
        request.TryGetProperty("options", out JsonElement options)
            && options.ValueKind == JsonValueKind.Object
            && options.TryGetProperty(name, out JsonElement value)
            ? value
            : null;
}
