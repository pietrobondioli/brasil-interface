using System;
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

    /// <summary>
    /// A whole-number argument. A whole number written 2.0 or 1e20 is saturated to the int range, so the library's own
    /// rule answers (DEC-336). Any other value that is not a whole number is a crash, as C# callers cannot write one.
    /// </summary>
    internal static long Whole(JsonElement request, int index)
    {
        JsonElement value = request.GetProperty("args")[index];
        if (value.TryGetInt64(out long whole))
        {
            return whole;
        }

        double d = value.GetDouble();
        if (Math.Truncate(d) != d)
        {
            throw new FormatException("argument is not a whole number");
        }

        return d >= 9.2233720368547758E18 ? long.MaxValue : d <= -9.2233720368547758E18 ? long.MinValue : (long)d;
    }

    /// <summary>A UF argument. Text is read; a value that is not text (null included) gives `rule` (C-NORM-9, or the domain's own; DEC-333).</summary>
    internal static string? UfArg(JsonElement request, int index, string rule)
    {
        JsonElement value = request.GetProperty("args")[index];
        return value.ValueKind is JsonValueKind.String or JsonValueKind.Null
            ? value.GetString()
            : throw new BrasilInterfaceException(ErrorKind.InvalidArgument, Function(request), rule, $"{Function(request)}: uf is not text", "uf");
    }

    private static string Function(JsonElement request) => request.GetProperty("fn").GetString() ?? "";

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
                throw new BrasilInterfaceException(ErrorKind.InvalidArgument, fn, "C-OPT-1", $"{fn}: unknown field {property.Name}", property.Name);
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
        if (!request.TryGetProperty("options", out JsonElement options) || options.ValueKind == JsonValueKind.Null)
        {
            return;
        }

        if (options.ValueKind != JsonValueKind.Object)
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidArgument, fn, "C-OPT-1", $"{fn}: options must be an object", "options");
        }

        IReadOnlyList<string> declared = Registry.DeclaredOptions[fn];
        foreach (JsonProperty property in options.EnumerateObject())
        {
            if (!declared.Contains(property.Name))
            {
                throw new BrasilInterfaceException(ErrorKind.InvalidArgument, fn, "C-OPT-1", $"{fn}: unknown option {property.Name}", property.Name);
            }
        }
    }

    internal static bool Flag(JsonElement request, string name, bool fallback) => Option(request, name) switch
    {
        null or { ValueKind: JsonValueKind.Null } => fallback,
        { ValueKind: JsonValueKind.True or JsonValueKind.False } value => value.GetBoolean(),
        _ => throw WrongType(request, name),
    };

    /// <summary>A text option. Null means absent, as in the library (C-OPT-2). A value that is not text is `rule` (C-OPT-2, or C-NORM-9 for a uf).</summary>
    internal static string? Text(JsonElement request, string name, string rule = "C-OPT-2") => Option(request, name) switch
    {
        null or { ValueKind: JsonValueKind.Null } => null,
        { ValueKind: JsonValueKind.String } value => value.GetString(),
        _ => throw WrongType(request, name, rule),
    };

    /// <summary>An enum option by its exact lowercase name. Text with no variant is invalid_argument naming the option (C-OPT-2).</summary>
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

        throw WrongType(request, name);
    }

    private static BrasilInterfaceException WrongType(JsonElement request, string name, string rule = "C-OPT-2")
    {
        string fn = Function(request);
        return new BrasilInterfaceException(ErrorKind.InvalidArgument, fn, rule, $"{fn}: option {name} has the wrong type", name);
    }

    /// <summary>The option, or null when the request has none, or its options are null (DEC-334).</summary>
    private static JsonElement? Option(JsonElement request, string name) =>
        request.TryGetProperty("options", out JsonElement options)
        && options.ValueKind == JsonValueKind.Object
        && options.TryGetProperty(name, out JsonElement value)
            ? value
            : null;
}
