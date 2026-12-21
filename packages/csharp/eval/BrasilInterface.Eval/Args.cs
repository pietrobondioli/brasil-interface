using System.Collections.Generic;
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

    /// <summary>
    /// The one check of a request's options, before its call (C-OPT-1). Missing means none. Anything but an object is
    /// invalid_argument for options, and a key the function does not declare is invalid_argument for that key.
    /// </summary>
    internal static void CheckOptions(JsonElement request, string fn)
    {
        if (!request.TryGetProperty("options", out JsonElement options))
        {
            return;
        }

        if (options.ValueKind != JsonValueKind.Object)
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidArgument, fn, $"{fn}: options must be an object", "options");
        }

        IReadOnlyList<string> declared = Registry.DeclaredOptions[fn];
        foreach (JsonProperty property in options.EnumerateObject())
        {
            if (!declared.Contains(property.Name))
            {
                throw new BrasilInterfaceException(ErrorKind.InvalidArgument, fn, $"{fn}: unknown option {property.Name}", property.Name);
            }
        }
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

    /// <summary>The option, or null when the request has none. CheckOptions has already made options an object.</summary>
    private static JsonElement? Option(JsonElement request, string name) =>
        request.TryGetProperty("options", out JsonElement options) && options.TryGetProperty(name, out JsonElement value)
            ? value
            : null;
}
