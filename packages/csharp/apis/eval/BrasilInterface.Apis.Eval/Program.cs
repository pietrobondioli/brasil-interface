using System.Text.Json;
using System.Text.Json.Nodes;

namespace BrasilInterface.Apis.Eval;

/// <summary>Eval program for conformance: one JSON request per stdin line, one JSON response per stdout line.</summary>
internal static class Program
{
    private static readonly JsonSerializerOptions Json = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };

    private static async Task Main()
    {
        string? line;
        while ((line = Console.ReadLine()) is not null)
        {
            if (!string.IsNullOrWhiteSpace(line))
            {
                await Console.Out.WriteLineAsync((await RespondAsync(line).ConfigureAwait(false)).ToJsonString()).ConfigureAwait(false);
            }
        }
    }

    /// <summary>The handler for one request line. Internal so the conformance tests run the same code.</summary>
    internal static async Task<JsonObject> RespondAsync(string line)
    {
        try
        {
            using JsonDocument document = JsonDocument.Parse(line);
            JsonElement request = document.RootElement;
            string fn = request.GetProperty("fn").GetString() ?? "";
            if (!Registry.Calls.TryGetValue(fn, out Func<JsonElement, Task<object?>>? call))
            {
                return new JsonObject { ["crash"] = $"unknown function: {fn}" };
            }

            Args.CheckOptions(request, fn);
            object? returns = await call(request).ConfigureAwait(false);
            return new JsonObject { ["returns"] = JsonSerializer.SerializeToNode(returns, Json) };
        }
        catch (BrasilInterfaceApiException e)
        {
            return new JsonObject { ["error"] = ErrorReply(e) };
        }
        catch (Exception e) when (e is not BrasilInterfaceApiException)
        {
            return new JsonObject { ["crash"] = e.ToString() };
        }
    }

    /// <summary>The five C-ERR-3 fields, and retryAfter in whole seconds (rounded half up, as the protocol counts them).</summary>
    private static JsonObject ErrorReply(BrasilInterfaceApiException e)
    {
        var reply = new JsonObject
        {
            ["kind"] = KindName(e.Kind),
            ["function"] = e.Function,
            ["message"] = e.Message,
            ["rule"] = JsonValue.Create(e.Rule),
            ["field"] = JsonValue.Create(e.Field),
        };
        if (e.RetryAfter is { } wait)
        {
            reply["retryAfter"] = (long)Math.Floor(wait.TotalSeconds + 0.5);
        }

        return reply;
    }

    private static string KindName(ApiErrorKind kind) => kind switch
    {
        ApiErrorKind.Network => "network",
        ApiErrorKind.Timeout => "timeout",
        ApiErrorKind.NotFound => "not_found",
        ApiErrorKind.RateLimited => "rate_limited",
        ApiErrorKind.Auth => "auth",
        ApiErrorKind.Upstream => "upstream",
        ApiErrorKind.InvalidArgument => "invalid_argument",
        ApiErrorKind.InvalidInput => "invalid_input",
        _ => throw new ArgumentOutOfRangeException(nameof(kind), kind, "no protocol name"),
    };
}
