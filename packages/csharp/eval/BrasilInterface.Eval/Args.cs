using System.Text.Json;

namespace BrasilInterface.Eval;

/// <summary>Reads JSON arguments and options of one request (tools/conformance/PROTOCOL.md).</summary>
internal static class Args
{
    internal static string? Str(JsonElement request, int index) =>
        request.GetProperty("args")[index].GetString();

    internal static bool Flag(JsonElement request, string name, bool fallback) =>
        Option(request, name) is { } value ? value.GetBoolean() : fallback;

    /// <summary>An enum option by its lowercase name. A value with no variant throws, which the runner reports as a crash.</summary>
    internal static T Choice<T>(JsonElement request, string name, string fallback)
        where T : struct, Enum
    {
        string text = Option(request, name) is { } value ? value.GetString() ?? "" : fallback;
        return Enum.TryParse(text, ignoreCase: true, out T result)
            ? result
            : throw new ArgumentException($"option {name} has no variant {text}");
    }

    private static JsonElement? Option(JsonElement request, string name) =>
        request.TryGetProperty("options", out JsonElement options) && options.TryGetProperty(name, out JsonElement value)
            ? value
            : null;
}
