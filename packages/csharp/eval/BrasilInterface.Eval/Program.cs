using System.Text.Json;
using System.Text.Json.Nodes;

namespace BrasilInterface.Eval;

/// <summary>Eval program for conformance: one JSON request per stdin line, one JSON response per stdout line.</summary>
internal static class Program
{
    private static readonly JsonSerializerOptions Json = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };

    private static void Main()
    {
        string? line;
        while ((line = Console.ReadLine()) is not null)
        {
            if (!string.IsNullOrWhiteSpace(line))
            {
                Console.Out.WriteLine(Respond(line).ToJsonString());
            }
        }
    }

    /// <summary>The handler for one request line. Internal so the conformance tests run the same code.</summary>
    internal static JsonObject Respond(string line)
    {
        try
        {
            using JsonDocument document = JsonDocument.Parse(line);
            JsonElement request = document.RootElement;
            string fn = request.GetProperty("fn").GetString() ?? "";
            if (!Registry.Calls.TryGetValue(fn, out Func<JsonElement, object?>? call))
            {
                return Crash($"unknown function: {fn}");
            }

            Args.CheckOptions(request, fn);
            return new JsonObject { ["returns"] = JsonSerializer.SerializeToNode(call(request), Json) };
        }
        catch (BrasilInterfaceException e)
        {
            return new JsonObject
            {
                ["error"] = new JsonObject
                {
                    ["kind"] = JsonValue.Create(KindName(e.Kind)),
                    ["function"] = JsonValue.Create(e.Function),
                    ["message"] = JsonValue.Create(e.Message),
                    ["rule"] = JsonValue.Create(e.Rule),
                    ["field"] = JsonValue.Create(e.Field),
                },
            };
        }
        catch (Exception e) when (e is not BrasilInterfaceException)
        {
            return Crash(e.ToString());
        }
    }

    private static JsonObject Crash(string text) => new() { ["crash"] = JsonValue.Create(text) };

    private static string KindName(ErrorKind kind) => kind switch
    {
        ErrorKind.InvalidInput => "invalid_input",
        ErrorKind.InvalidCheckDigit => "invalid_check_digit",
        ErrorKind.InvalidArgument => "invalid_argument",
        ErrorKind.Unsupported => "unsupported",
        ErrorKind.OutOfRange => "out_of_range",
        _ => throw new ArgumentOutOfRangeException(nameof(kind), kind, "no protocol name"),
    };
}
