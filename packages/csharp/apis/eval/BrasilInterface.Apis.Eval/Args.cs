using System.Collections.Generic;
using System.Linq;
using System.Text.Json;

namespace BrasilInterface.Apis.Eval;

/// <summary>Reads JSON arguments and options of one request (tools/conformance/PROTOCOL.md). A timeout is in seconds.</summary>
internal static class Args
{
    internal static string? Str(JsonElement request, int index) =>
        request.GetProperty("args")[index].GetString();

    internal static long Whole(JsonElement request, int index) =>
        request.GetProperty("args")[index].GetInt64();

    /// <summary>A text option. Null means absent, as in the library (C-OPT-2).</summary>
    internal static string? Text(JsonElement request, string name) => Option(request, name) switch
    {
        null or { ValueKind: JsonValueKind.Null } => null,
        { ValueKind: JsonValueKind.String } value => value.GetString(),
        _ => throw WrongType(request, name),
    };

    /// <summary>
    /// An enum option by its camelCase name (C-NAME-4). Text with no variant gives an undefined value, which the library
    /// refuses with its own rule (C-OPT-2, cep.R16).
    /// </summary>
    internal static T Choice<T>(JsonElement request, string name, string fallback)
        where T : struct, Enum
    {
        string? text = Option(request, name) switch
        {
            null or { ValueKind: JsonValueKind.Null } => fallback,
            { ValueKind: JsonValueKind.String } value => value.GetString(),
            _ => throw WrongType(request, name),
        };
        foreach (T variant in Enum.GetValues<T>())
        {
            if (JsonNamingPolicy.CamelCase.ConvertName(variant.ToString()) == text)
            {
                return variant;
            }
        }

        return (T)Enum.ToObject(typeof(T), -1);
    }

    /// <summary>
    /// The URL as the client gets it. Text no Uri accepts becomes a relative one, which the client refuses as invalid_argument
    /// for baseUrl, so the error the reply carries is the library's own.
    /// </summary>
    internal static Uri? Url(JsonElement request, string name)
    {
        if (Text(request, name) is not { } text)
        {
            return null;
        }

        return Uri.TryCreate(text, UriKind.RelativeOrAbsolute, out Uri? url) ? url : new Uri("/", UriKind.Relative);
    }

    internal static TimeSpan Seconds(JsonElement request, string name, int fallback) => Option(request, name) switch
    {
        null => TimeSpan.FromSeconds(fallback),
        { ValueKind: JsonValueKind.Number } value => TimeSpan.FromSeconds(value.GetDouble()),
        _ => throw WrongType(request, name),
    };

    private static BrasilInterfaceApiException WrongType(JsonElement request, string name) =>
        BrasilInterfaceApiException.BadArgument(request.GetProperty("fn").GetString() ?? "", name, "C-OPT-2", $"option {name} has the wrong type");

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
            throw new BrasilInterfaceApiException(ApiErrorKind.InvalidArgument, fn, "C-OPT-1", $"{fn}: options must be an object", field: "options");
        }

        IReadOnlyList<string> declared = Registry.DeclaredOptions[fn];
        foreach (JsonProperty property in options.EnumerateObject())
        {
            if (!declared.Contains(property.Name))
            {
                throw new BrasilInterfaceApiException(ApiErrorKind.InvalidArgument, fn, "C-OPT-1", $"{fn}: unknown option {property.Name}", field: property.Name);
            }
        }
    }

    /// <summary>The option, or null when the request has none. CheckOptions has already made options an object.</summary>
    private static JsonElement? Option(JsonElement request, string name) =>
        request.TryGetProperty("options", out JsonElement options) && options.TryGetProperty(name, out JsonElement value)
            ? value
            : null;
}
