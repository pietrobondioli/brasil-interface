using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;

namespace BrasilInterface.Apis.Eval;

/// <summary>Reads JSON arguments and options of one request (tools/conformance/PROTOCOL.md). A timeout is in seconds.</summary>
internal static class Args
{
    /// <summary>A text argument. Null stays null: the library refuses it by its own rule.</summary>
    internal static string? Str(JsonElement request, int index)
    {
        JsonElement value = request.GetProperty("args")[index];
        return value.ValueKind is JsonValueKind.String or JsonValueKind.Null ? value.GetString() : throw NotText(index);
    }

    /// <summary>The argument at an index is not text, which a C# string cannot hold (C-NORM-1). Data has the index.</summary>
    private static InvalidCastException NotText(int index)
    {
        var refusal = new InvalidCastException($"not representable: argument {index} is not a string in C#");
        refusal.Data["index"] = index;
        return refusal;
    }

    /// <summary>
    /// A whole-number argument. A whole number written 2.0 or 1e20 is saturated to the int range, and any
    /// other value is -1, which no function takes, so the library's own rule answers (DEC-336).
    /// </summary>
    internal static long Whole(JsonElement request, int index)
    {
        JsonElement value = request.GetProperty("args")[index];
        if (value.ValueKind != JsonValueKind.Number)
        {
            return -1;
        }

        if (value.TryGetInt64(out long whole))
        {
            return whole;
        }

        double d = value.GetDouble();
        if (Math.Truncate(d) != d)
        {
            return -1;
        }

        return d >= 9.2233720368547758E18 ? long.MaxValue : d <= -9.2233720368547758E18 ? long.MinValue : (long)d;
    }

    /// <summary>A UF argument. Text is read; a value that is not text (null included) gives `rule` (C-NORM-9, or the domain's own; DEC-333).</summary>
    internal static string? UfArg(JsonElement request, int index, string rule)
    {
        JsonElement value = request.GetProperty("args")[index];
        if (value.ValueKind is JsonValueKind.String or JsonValueKind.Null)
        {
            return value.GetString();
        }

        throw BrasilInterfaceApiException.BadArgument(Function(request), "uf", rule, "uf is not text");
    }

    private static string Function(JsonElement request) => request.GetProperty("fn").GetString() ?? "";

    /// <summary>A text option. Null means absent, as in the library (C-OPT-2). A value that is not text is `rule` (C-OPT-2, or C-NORM-9 for a uf).</summary>
    internal static string? Text(JsonElement request, string name, string rule = "C-OPT-2") => Option(request, name) switch
    {
        null or { ValueKind: JsonValueKind.Null } => null,
        { ValueKind: JsonValueKind.String } value => value.GetString(),
        _ => throw WrongType(request, name, rule),
    };

    /// <summary>
    /// An enum option by its camelCase name (C-NAME-4). Text with no variant gives an undefined value, which the library
    /// refuses with its own rule (C-OPT-2, cep.R23).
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
        null or { ValueKind: JsonValueKind.Null } => TimeSpan.FromSeconds(fallback),
        { ValueKind: JsonValueKind.Number } value => TimeSpan.FromSeconds(value.GetDouble()),
        _ => throw WrongType(request, name),
    };

    private static BrasilInterfaceApiException WrongType(JsonElement request, string name, string rule = "C-OPT-2") =>
        BrasilInterfaceApiException.BadArgument(Function(request), name, rule, $"option {name} has the wrong type");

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

    /// <summary>The option, or null when the request has none, or its options are null (DEC-334).</summary>
    private static JsonElement? Option(JsonElement request, string name) =>
        request.TryGetProperty("options", out JsonElement options)
        && options.ValueKind == JsonValueKind.Object
        && options.TryGetProperty(name, out JsonElement value)
            ? value
            : null;
}
