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

    /// <summary>The URL, relative or not, so the client can refuse a relative one. Text no Uri accepts is invalid_argument.</summary>
    internal static Uri? Url(JsonElement request, string name)
    {
        if (Text(request, name) is not { } text)
        {
            return null;
        }

        if (Uri.TryCreate(text, UriKind.RelativeOrAbsolute, out Uri? url))
        {
            return url;
        }

        string fn = request.GetProperty("fn").GetString() ?? "";
        throw new BrasilInterfaceApiException(ApiErrorKind.InvalidArgument, fn, $"{fn}: baseUrl is not a URL");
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
