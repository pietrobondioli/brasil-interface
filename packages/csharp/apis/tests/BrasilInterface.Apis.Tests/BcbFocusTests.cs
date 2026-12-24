using System.Text.RegularExpressions;
using Xunit;

namespace BrasilInterface.Apis.Tests;

/// <summary>Focus reads on a scripted transport: the indicator, the rows, and each reply shape (bcbFocus.R1 to R8).</summary>
public class BcbFocusTests
{
    private const string Prefix = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?";
    private const string Suffix = "&$orderby=Data%20desc,DataReferencia%20desc&$format=json";
    private const string Row = "{\"Indicador\":\"IPCA\",\"IndicadorDetalhe\":null,\"Data\":\"2026-12-18\",\"DataReferencia\":\"2030\","
        + "\"Media\":13.50,\"Mediana\":13.0,\"DesvioPadrao\":0.5804,\"Minimo\":3.0,\"Maximo\":6.78,"
        + "\"numeroRespondentes\":118,\"baseCalculo\":0}";

    [Fact]
    public async Task EveryRowKeepsItsDecimalTextAndItsNulls()
    {
        using var script = new Script(Script.Reply(200, "{\"value\":[" + Row + "]}"));
        IReadOnlyList<Expectation> rows = await BcbFocus.GetExpectationsAsync("IPCA", null, script.Http);
        Assert.Equal(
            new Expectation("IPCA", null, "2026-12-18", "2030", "13.5", "13", "0.5804", "3", "6.78", 118, 0),
            Assert.Single(rows));
        Assert.StartsWith(Prefix + "$filter=Indicador%20eq%20%27IPCA%27", script.Uris[0], StringComparison.Ordinal);
    }

    [Fact]
    public async Task NullMinMaxAndRespondentsAreNone()
    {
        string row = Row
            .Replace("\"Minimo\":3.0", "\"Minimo\":null", StringComparison.Ordinal)
            .Replace("\"Maximo\":6.78", "\"Maximo\":null", StringComparison.Ordinal)
            .Replace("\"numeroRespondentes\":118", "\"numeroRespondentes\":null", StringComparison.Ordinal);
        using var script = new Script(Script.Reply(200, "{\"value\":[" + row + "]}"));
        Expectation found = Assert.Single(await BcbFocus.GetExpectationsAsync("IPCA", null, script.Http));
        Assert.Null(found.Min);
        Assert.Null(found.Max);
        Assert.Null(found.Respondents);
    }

    [Fact]
    public async Task ADetailTextIsKept()
    {
        string row = Row.Replace("\"IndicadorDetalhe\":null", "\"IndicadorDetalhe\":\"Taxa\"", StringComparison.Ordinal);
        using var script = new Script(Script.Reply(200, "{\"value\":[" + row + "]}"));
        Assert.Equal("Taxa", Assert.Single(await BcbFocus.GetExpectationsAsync("IPCA", null, script.Http)).Detail);
    }

    [Fact]
    public async Task AnEmptyListIsNoRows()
    {
        using var script = new Script(Script.Reply(200, "{\"value\":[]}"));
        Assert.Empty(await BcbFocus.GetExpectationsAsync("XYZ", null, script.Http));
    }

    [Fact]
    public async Task TheIndicatorIsSentAsAnODataLiteralPercentEncoded()
    {
        using var script = new Script(Script.Reply(200, "{\"value\":[]}"), Script.Reply(200, "{\"value\":[]}"));
        await BcbFocus.GetExpectationsAsync("  IPCA'X \u00e9 ", null, script.Http);
        Assert.Equal(Prefix + "$filter=Indicador%20eq%20%27IPCA%27%27X%20%C3%A9%27" + Suffix, script.Uris[0]);
        await BcbFocus.GetExpectationsAsync("A-._~", null, script.Http);
        Assert.Equal(Prefix + "$filter=Indicador%20eq%20%27A-._~%27" + Suffix, script.Uris[1]);
    }

    [Fact]
    public async Task TheIndicatorErrorsNameRuleR1AndA404NamesRuleR6()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbFocus.GetExpectationsAsync(null, null, script.Http));
        Assert.Equal("bcbFocus.R1", error.Rule);
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbFocus.GetExpectationsAsync(new string('x', 257), null, script.Http));
        Assert.Equal("bcbFocus.R1", error.Rule);
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbFocus.GetExpectationsAsync("  ", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("bcbFocus.R1", error.Rule);
        Assert.Empty(script.Uris);

        using var missing = new Script(Script.Reply(404, ""));
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbFocus.GetExpectationsAsync("IPCA", null, missing.Http));
        Assert.Equal(ApiErrorKind.NotFound, error.Kind);
        Assert.Equal("bcbFocus.R6", error.Rule);
    }

    [Fact]
    public async Task AnIndicatorThatIsNotTextOrHasALoneSurrogateIsInvalidInput()
    {
        using var script = new Script();
        string loneSurrogate = "IPCA" + (char)0xD800;
        foreach (string? indicator in new[] { null, loneSurrogate })
        {
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbFocus.GetExpectationsAsync(indicator, null, script.Http));
            Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
            Assert.Equal("indicator", error.Field);
        }
    }

    [Fact]
    public async Task AnIndicatorOver256CodePointsIsInvalidArgument()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbFocus.GetExpectationsAsync(new string('x', 257), null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal(("indicator", "bcbFocus.R1"), (error.Field, error.Rule));
    }

    [Theory]
    [InlineData("")]
    [InlineData("  \u0085\u3000  ")]
    public async Task AnEmptyIndicatorAfterTrimIsInvalidArgument(string indicator)
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbFocus.GetExpectationsAsync(indicator, null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("indicator", error.Field);
    }

    [Theory]
    [InlineData("Data", "\"2026-02-30\"")]
    [InlineData("Data", "\"2026-1-05\"")]
    [InlineData("Indicador", "null")]
    [InlineData("IndicadorDetalhe", "5")]
    [InlineData("numeroRespondentes", "1.5")]
    [InlineData("baseCalculo", "\"10\"")]
    [InlineData("baseCalculo", "null")]
    [InlineData("Media", "1e-07")]
    [InlineData("Media", "\"13.5\"")]
    [InlineData("Minimo", null)]
    [InlineData("baseCalculo", null)]
    [InlineData("IndicadorDetalhe", null)]
    public async Task ARowOfAnotherShapeIsUpstream(string key, string? json)
    {
        string row = json is null
            ? Regex.Replace(Row, ",\"" + key + "\":[^,}]*", string.Empty)
            : Regex.Replace(Row, "\"" + key + "\":[^,}]*", "\"" + key + "\":" + json);
        using var script = new Script(Script.Reply(200, "{\"value\":[" + row + "]}"));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbFocus.GetExpectationsAsync("IPCA", null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Theory]
    [InlineData("{}")]
    [InlineData("{\"value\":5}")]
    [InlineData("{\"value\":[5]}")]
    [InlineData("fora do formato")]
    public async Task AReplyWithoutAValueListIsUpstream(string body)
    {
        using var script = new Script(Script.Reply(200, body));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbFocus.GetExpectationsAsync("IPCA", null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task A404IsNotFound()
    {
        using var script = new Script(Script.Reply(404, "{\"erro\":\"nao existe\"}"));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbFocus.GetExpectationsAsync("IPCA", null, script.Http));
        Assert.Equal(ApiErrorKind.NotFound, error.Kind);
    }
}
