using System.Text.Json.Nodes;
using BrasilInterface.Eval;
using Xunit;

namespace BrasilInterface.Tests;

/// <summary>Options of a wrong JSON type, which no options class can hold.</summary>
public class EvalOptionTests
{
    private static JsonObject Respond(string fn, string arg, string option) =>
        Program.Respond("{\"fn\":\"" + fn + "\",\"args\":[" + arg + "],\"options\":{" + option + "}}");

    [Theory]
    [InlineData("cpf.format", "\"52998224725\"", "obfuscate", "null")]
    [InlineData("cpf.format", "\"52998224725\"", "obfuscate", "1")]
    [InlineData("voterId.isValid", "\"102345670388\"", "mode", "null")]
    [InlineData("date.getHolidays", "2026", "uf", "[]")]
    public void AWrongTypeIsInvalidArgumentNamingTheOption(string fn, string arg, string key, string value)
    {
        JsonNode? error = Respond(fn, arg, $"\"{key}\":{value}")["error"];
        Assert.Equal("invalid_argument", error?["kind"]?.GetValue<string>());
        Assert.Equal(fn, error?["function"]?.GetValue<string>());
        Assert.Equal(key, error?["field"]?.GetValue<string>());
    }

    [Fact]
    public void NullMeansAbsentForANullableOption() =>
        Assert.True(Respond("date.isHoliday", "\"2026-01-01\"", "\"uf\":null")["returns"]?.GetValue<bool>());

    [Fact]
    public void AnEnumStringIsReadExactly()
    {
        JsonNode? error = Respond("voterId.isValid", "\"102345670388\"", "\"mode\":\"Strict\"")["error"];
        Assert.Equal("invalid_argument", error?["kind"]?.GetValue<string>());
        Assert.Equal("mode", error?["field"]?.GetValue<string>());
    }
}
