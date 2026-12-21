using System.Text.Json;

namespace BrasilInterface.Apis.Eval;

/// <summary>Reads JSON arguments and options of one request (tools/conformance/PROTOCOL.md). A timeout is in seconds.</summary>
internal static class Args
{
    internal static string? Str(JsonElement request, int index) =>
        request.GetProperty("args")[index].GetString();

    internal static long Whole(JsonElement request, int index) =>
        request.GetProperty("args")[index].GetInt64();

    internal static string? Text(JsonElement request, string name) =>
        Option(request, name) is { } value ? value.GetString() : null;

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

    internal static TimeSpan Seconds(JsonElement request, string name, int fallback) =>
        TimeSpan.FromSeconds(Option(request, name) is { } value ? value.GetDouble() : fallback);

    /// <summary>The option, or null when the request has none. A null options object counts as none.</summary>
    private static JsonElement? Option(JsonElement request, string name) =>
        request.TryGetProperty("options", out JsonElement options)
            && options.ValueKind == JsonValueKind.Object
            && options.TryGetProperty(name, out JsonElement value)
            ? value
            : null;
}
