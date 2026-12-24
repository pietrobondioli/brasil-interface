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
    [InlineData("cpf.format", "\"52998224725\"", "obfuscate", "1")]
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

    [Theory]
    [InlineData("cpf.isValid", "52998224725", "not representable: argument 0 is not a string in C#")]
    [InlineData("cpf.isValid", "\"52998224725\",\"x\"", "cpf.isValid takes 1 arguments, got 2")]
    public void ARequestCSharpCannotSendIsRefused(string fn, string args, string message) =>
        Assert.Equal(message, Respond(fn, args, "")["refused"]?.GetValue<string>());

    [Theory]
    [InlineData("date.isBusinessDay", "5", "\"uf\":\"XX\"", "C-NORM-9")]
    [InlineData("date.addBusinessDays", "5,1.5", "", "date.R18")]
    public void AnOptionOrAnotherArgumentIsJudgedBeforeOneThatIsNotText(string fn, string args, string options, string rule) =>
        Assert.Equal(rule, Respond(fn, args, options)["error"]?["rule"]?.GetValue<string>());

    [Fact]
    public void ARequestLineEndsAtTheNewlineOnly()
    {
        using var input = new StringReader("a\rb\r\n\nc");
        Assert.Equal(["a\rb\r", "", "c"], Program.Lines(input));
    }
}
