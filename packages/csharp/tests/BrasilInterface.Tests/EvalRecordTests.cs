using System.Text.Json.Nodes;
using BrasilInterface.Eval;
using Xunit;

namespace BrasilInterface.Tests;

/// <summary>A record field that is not text: the first bad field in contract order decides (DEC-366).</summary>
public class EvalRecordTests
{
    private const string Head = "\"pixKey\":\"123456789\",\"merchantName\":\"Fulano\",\"merchantCity\":\"BRASILIA\"";

    private static JsonNode? Error(string fields) =>
        Program.Respond("{\"fn\":\"pixCode.build\",\"args\":[{" + fields + "}],\"options\":{}}")["error"];

    [Theory]
    [InlineData("\"pixKey\":\"a b\",\"merchantCity\":5", "pixCode.R33", "pixKey")]
    [InlineData("\"pixKey\":\"a b\"", "pixCode.R33", "pixKey")]
    [InlineData("\"pixKey\":\"\",\"amount\":10", "pixCode.R33", "pixKey")]
    [InlineData("\"merchantName\":\"Fulano\",\"merchantCity\":\"BRASILIA\"", "pixCode.R34", "pixKey")]
    [InlineData(Head + ",\"amount\":\"1.234\",\"txid\":5", "pixCode.R22", "amount")]
    [InlineData(Head + ",\"amount\":10,\"description\":\"x\"", "pixCode.R34", "amount")]
    [InlineData(Head + ",\"txid\":5,\"description\":\"x\"", "pixCode.R34", "txid")]
    public void TheFirstBadFieldInContractOrderIsNamed(string fields, string rule, string field)
    {
        JsonNode? error = Error(fields);
        Assert.Equal(rule, error?["rule"]?.GetValue<string>());
        Assert.Equal(field, error?["field"]?.GetValue<string>());
    }
}
