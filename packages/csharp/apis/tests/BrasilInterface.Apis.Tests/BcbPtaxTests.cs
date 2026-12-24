using Xunit;

namespace BrasilInterface.Apis.Tests;

/// <summary>PTAX reads on a scripted transport: the argument checks, the closing bulletin, and the errors (bcbPtax.R1 to R8).</summary>
public class BcbPtaxTests
{
    private const string UsdPath = "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)?@moeda='USD'&@dataCotacao='03-15-2024'&$format=json";
    private const string Closing = "{\"cotacaoCompra\":4.9931,\"cotacaoVenda\":4.9937,\"dataHoraCotacao\":\"2024-03-15 15:16:04.201\",\"tipoBoletim\":\"Fechamento PTAX\"}";

    [Fact]
    public async Task EveryPtaxErrorNamesItsRule()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync("US", "2024-03-15", null, script.Http));
        Assert.Equal("bcbPtax.R1", error.Rule);
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync(new string('U', 257), "2024-03-15", null, script.Http));
        Assert.Equal("bcbPtax.R1", error.Rule);
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync("U" + (char)0xD800 + "D", "2024-03-15", null, script.Http));
        Assert.Equal("bcbPtax.R1", error.Rule);
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync("USD", "2026-02-30", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("date", error.Field);
        Assert.Equal("bcbPtax.R2", error.Rule);
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync("USD", "2024-03-15", new ClientOptions { Timeout = TimeSpan.Zero }, script.Http));
        Assert.Equal("C-NET-2", error.Rule);
        Assert.Empty(script.Uris);

        using var missing = new Script(Script.Reply(404, ""));
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync("USD", "2024-03-15", null, missing.Http));
        Assert.Equal(ApiErrorKind.NotFound, error.Kind);
        Assert.Equal("bcbPtax.R6", error.Rule);
    }

    [Fact]
    public async Task TheClosingBulletinGivesTheRateWithItsDecimalText()
    {
        using var script = new Script(Script.Reply(200, "{\"value\":[{\"tipoBoletim\":\"Abertura\",\"dataHoraCotacao\":\"2024-03-15 10:00\"}," + Closing + "]}"));
        PtaxRate? rate = await BcbPtax.GetRateAsync(" usd ", "2024-03-15", null, script.Http);
        Assert.Equal(new PtaxRate("2024-03-15", "USD", "4.9931", "4.9937"), rate);
        Assert.Equal(UsdPath, script.Uris[0]);
    }

    [Fact]
    public async Task TheLatestClosingBulletinWinsWhateverItsPosition()
    {
        const string earlier = "{\"cotacaoCompra\":13.50,\"cotacaoVenda\":13.0,\"dataHoraCotacao\":\"2024-03-15 09:00:00.000\",\"tipoBoletim\":\"Fechamento PTAX\"}";
        using (var later = new Script(Script.Reply(200, "{\"value\":[" + Closing + "," + earlier + "]}")))
        {
            Assert.Equal(new PtaxRate("2024-03-15", "USD", "4.9931", "4.9937"), await BcbPtax.GetRateAsync("USD", "2024-03-15", null, later.Http));
        }

        using var only = new Script(Script.Reply(200, "{\"value\":[" + earlier + "]}"));
        Assert.Equal(new PtaxRate("2024-03-15", "USD", "13.5", "13"), await BcbPtax.GetRateAsync("USD", "2024-03-15", null, only.Http));
    }

    [Fact]
    public async Task ABulletinAtTheSameTimeAsTheLatestDoesNotReplaceIt()
    {
        const string sameTime = "{\"cotacaoCompra\":6.1,\"cotacaoVenda\":6.2,\"dataHoraCotacao\":\"2024-03-15 15:16:04.201\",\"tipoBoletim\":\"Fechamento PTAX\"}";
        using var script = new Script(Script.Reply(200, "{\"value\":[" + Closing + "," + sameTime + "]}"));
        Assert.Equal(new PtaxRate("2024-03-15", "USD", "4.9931", "4.9937"), await BcbPtax.GetRateAsync("USD", "2024-03-15", null, script.Http));
    }

    [Fact]
    public async Task AReplyWithoutAClosingBulletinIsNull()
    {
        using var script = new Script(Script.Reply(200, "{\"value\":[{\"tipoBoletim\":\"Intermediario\",\"dataHoraCotacao\":\"x\"}]}"));
        Assert.Null(await BcbPtax.GetRateAsync("USD", "2024-03-15", null, script.Http));
    }

    [Theory]
    [InlineData("")]
    [InlineData("US")]
    [InlineData("US D")]
    [InlineData("U1D")]
    [InlineData("USDX")]
    [InlineData("\u00daSD")]
    public async Task ACurrencyThatIsNotThreeAsciiLettersIsInvalidArgumentBeforeAnyRequest(string currency)
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync(currency, "2024-03-15", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("currency", error.Field);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task ACurrencyThatIsNotTextOrHasALoneSurrogateIsInvalidInput()
    {
        using var script = new Script();
        string loneSurrogate = "U" + (char)0xD800 + "D";
        foreach (string? currency in new[] { null, loneSurrogate })
        {
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync(currency, "2024-03-15", null, script.Http));
            Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
            Assert.Equal("currency", error.Field);
        }
    }

    [Fact]
    public async Task ACurrencyOver256CodePointsIsInvalidArgument()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync(new string('A', 257), "2024-03-15", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal(("currency", "bcbPtax.R1"), (error.Field, error.Rule));
    }

    [Theory]
    [InlineData(null)]
    [InlineData("2024-02-30")]
    [InlineData("2024-3-15")]
    [InlineData("2024-03-15 ")]
    [InlineData(" 2024-03-15")]
    [InlineData("+024-03-15")]
    [InlineData("12024-03-15")]
    [InlineData("2024-03-1")]
    [InlineData("\u0662\u0660\u0662\u0664-03-15")]
    public async Task ADateThatIsNoRealDayIsInvalidInputNamingTheDate(string? date)
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync("USD", date, null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("date", error.Field);
    }

    [Fact]
    public async Task BadOptionsAreCheckedBeforeTheArguments()
    {
        using var script = new Script();
        var zero = new ClientOptions { Timeout = TimeSpan.Zero };
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync(null, "2024-02-30", zero, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("timeout", error.Field);
    }

    [Theory]
    [InlineData("{}")]
    [InlineData("{\"value\":5}")]
    [InlineData("{\"value\":[5]}")]
    [InlineData("{\"value\":[{\"tipoBoletim\":\"Fechamento PTAX\",\"dataHoraCotacao\":7,\"cotacaoCompra\":1}]}")]
    [InlineData("{\"value\":[{\"tipoBoletim\":\"Fechamento PTAX\",\"dataHoraCotacao\":\"x\",\"cotacaoCompra\":1}]}")]
    [InlineData("{\"value\":[{\"tipoBoletim\":\"Fechamento PTAX\",\"dataHoraCotacao\":\"x\",\"cotacaoCompra\":1,\"cotacaoVenda\":1e-07}]}")]
    public async Task AReplyWithAnUnknownShapeIsUpstream(string body)
    {
        using var script = new Script(Script.Reply(200, body));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync("USD", "2024-03-15", null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task A404IsNotFoundNotNull()
    {
        using var script = new Script(Script.Reply(404, "nao existe"));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbPtax.GetRateAsync("USD", "2024-03-15", null, script.Http));
        Assert.Equal(ApiErrorKind.NotFound, error.Kind);
    }
}
