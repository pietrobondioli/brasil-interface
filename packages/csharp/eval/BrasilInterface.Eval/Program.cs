using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace BrasilInterface.Eval;

/// <summary>Eval program for conformance: one JSON request per stdin line, one JSON response per stdout line.</summary>
internal static class Program
{
    private static readonly JsonSerializerOptions Json = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };

    private static void Main()
    {
        using var input = new StreamReader(Console.OpenStandardInput());
        foreach (string line in Lines(input))
        {
            if (!string.IsNullOrWhiteSpace(line))
            {
                Console.Out.WriteLine(Respond(line).ToJsonString());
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

            int given = request.TryGetProperty("args", out JsonElement args) ? args.GetArrayLength() : 0;
            int takes = Registry.Params[fn].Count;
            if (given > takes)
            {
                return new JsonObject { ["refused"] = $"{fn} takes {takes} arguments, got {given}" };
            }

            Args.CheckOptions(request, fn);
            return new JsonObject { ["returns"] = JsonSerializer.SerializeToNode(Send(call, fn, request, []), Json) };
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
        catch (InvalidCastException e) when (e.Data["index"] is int)
        {
            return new JsonObject { ["refused"] = JsonValue.Create(e.Message) };
        }
        catch (Exception e) when (e is not BrasilInterfaceException)
        {
            return Crash(e.ToString());
        }
    }

    /// <summary>
    /// The call. An argument that is not text goes as the empty text, which every function refuses, so an error of an option
    /// or of another argument still comes first (C-SIG-12). `unsent` names the arguments that already went so.
    /// </summary>
    private static object? Send(Func<JsonElement, object?> call, string fn, JsonElement request, string[] unsent)
    {
        try
        {
            return call(request);
        }
        catch (InvalidCastException refusal) when (refusal.Data["index"] is int index)
        {
            // A record field that is not text is blanked, and the fields from it on count as its own: an error of one
            // of them is not one that comes before it.
            string[] names = [.. unsent, .. refusal.Data["fields"] as string[] ?? [Registry.Params[fn][index]]];
            JsonObject empty = JsonObject.Create(request)!;
            if (refusal.Data["field"] is string field)
            {
                empty["args"]![index]!.AsObject()[field] = "";
            }
            else
            {
                empty["args"]![index] = "";
            }

            JsonElement sent = JsonSerializer.SerializeToElement(empty);
            try
            {
                _ = Send(call, fn, sent, names);
            }
            catch (BrasilInterfaceException e) when (e.Field is null || names.Contains(e.Field))
            {
                // The empty text itself was refused: nothing comes before it.
            }
            catch (InvalidCastException)
            {
                // A later argument or field that is not text: this one comes first.
            }

            if (refusal.Data["error"] is BrasilInterfaceException error)
            {
                throw error;
            }

            throw;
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
