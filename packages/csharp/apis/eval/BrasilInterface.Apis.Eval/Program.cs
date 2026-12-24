using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace BrasilInterface.Apis.Eval;

/// <summary>Eval program for conformance: one JSON request per stdin line, one JSON response per stdout line.</summary>
internal static class Program
{
    private static readonly JsonSerializerOptions Json = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };

    private static async Task Main()
    {
        using var input = new StreamReader(Console.OpenStandardInput());
        foreach (string line in Lines(input))
        {
            if (!string.IsNullOrWhiteSpace(line))
            {
                await Console.Out.WriteLineAsync((await RespondAsync(line).ConfigureAwait(false)).ToJsonString()).ConfigureAwait(false);
            }
        }
    }

    /// <summary>The lines of the input, split at U+000A only: StreamReader.ReadLine also ends a line at a CR (DEC-336).</summary>
    internal static IEnumerable<string> Lines(TextReader input)
    {
        var line = new StringBuilder();
        for (int c = input.Read(); c >= 0; c = input.Read())
        {
            if (c != '\n')
            {
                line.Append((char)c);
                continue;
            }

            yield return line.ToString();
            line.Clear();
        }

        yield return line.ToString();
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

            int given = request.TryGetProperty("args", out JsonElement args) ? args.GetArrayLength() : 0;
            int takes = Registry.Params[fn].Count;
            if (given > takes)
            {
                return new JsonObject { ["refused"] = $"{fn} takes {takes} arguments, got {given}" };
            }

            Args.CheckOptions(request, fn);
            object? returns = await SendAsync(call, fn, request, []).ConfigureAwait(false);
            return new JsonObject { ["returns"] = JsonSerializer.SerializeToNode(returns, Json) };
        }
        catch (BrasilInterfaceApiException e)
        {
            return new JsonObject { ["error"] = ErrorReply(e) };
        }
        catch (InvalidCastException e) when (e.Data["index"] is int)
        {
            return new JsonObject { ["refused"] = e.Message };
        }
        catch (Exception e) when (e is not BrasilInterfaceApiException)
        {
            return new JsonObject { ["crash"] = e.ToString() };
        }
    }

    /// <summary>
    /// The call. An argument that is not text goes as the empty text, which every function refuses, so an error of an option
    /// or of another argument still comes first (C-SIG-12). `unsent` names the arguments that already went so.
    /// </summary>
    private static async Task<object?> SendAsync(Func<JsonElement, Task<object?>> call, string fn, JsonElement request, string[] unsent)
    {
        try
        {
            return await call(request).ConfigureAwait(false);
        }
        catch (InvalidCastException refusal) when (refusal.Data["index"] is int index)
        {
            string[] names = [.. unsent, Registry.Params[fn][index]];
            JsonObject empty = JsonObject.Create(request)!;
            empty["args"]![index] = "";
            JsonElement sent = JsonSerializer.SerializeToElement(empty);
            try
            {
                _ = await SendAsync(call, fn, sent, names).ConfigureAwait(false);
            }
            catch (BrasilInterfaceApiException e) when (e.Field is null || names.Contains(e.Field))
            {
                // The empty text itself was refused: nothing comes before it.
            }

            throw;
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
