using Xunit;

namespace BrasilInterface.Apis.Tests;

/// <summary>The cep search on a scripted transport: the URL, the reply, and the checks before any request (cep.R13, R14, R28).</summary>
public class CepTests
{
    private const string PaulistaJson = """[{"cep":"01310-100","logradouro":"Avenida Paulista","complemento":"","bairro":"Bela Vista","localidade":"São Paulo","uf":"SP","ibge":"3550308"}]""";

    [Fact]
    public async Task ASearchEncodesTheTermsAndKeepsTheOrderOfTheReply()
    {
        using var script = new Script(Script.Reply(200, PaulistaJson));
        IReadOnlyList<CepAddress> found = await Cep.GetInfoByAddressAsync("sp", "São Paulo", "Paulista", null, script.Http);
        Assert.Equal("https://viacep.com.br/ws/SP/S%C3%A3o%20Paulo/Paulista/json/", script.Uris[0]);
        Assert.Equal(new CepAddress("01310100", "SP", "São Paulo", "Bela Vista", "Avenida Paulista"), found.Single());
    }

    [Fact]
    public async Task AnEmptySearchIsAnEmptyList()
    {
        using var script = new Script(Script.Reply(200, "[]"));
        Assert.Empty(await Cep.GetInfoByAddressAsync("SP", "São Paulo", "Zzqxw", null, script.Http));
    }

    [Fact]
    public async Task ABadUfOrAShortTermIsCheckedBeforeAnyRequest()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetInfoByAddressAsync("XX", "São Paulo", "Paulista", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("uf", error.Field);

        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetInfoByAddressAsync("SP", " Sa ", "Paulista", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("city", error.Field);
        Assert.Equal("cep.R13", error.Rule);

        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetInfoByAddressAsync("SP", "São Paulo", "Pa", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("street", error.Field);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AReplyThatIsNotAListOrHasAnotherCepIsUpstream()
    {
        using var notList = new Script(Script.Reply(200, "{}"));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetInfoByAddressAsync("SP", "São Paulo", "Paulista", null, notList.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);

        using var shortCep = new Script(Script.Reply(200, """[{"cep":"0131-100","logradouro":"a","bairro":"b","localidade":"c","uf":"SP"}]"""));
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetInfoByAddressAsync("SP", "São Paulo", "Paulista", null, shortCep.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task A404IsNotFoundForASearch()
    {
        using var script = new Script(Script.Reply(404, ""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetInfoByAddressAsync("SP", "São Paulo", "Paulista", null, script.Http));
        Assert.Equal(ApiErrorKind.NotFound, error.Kind);
    }

    private const string ViaCepJson = """{"cep":"01001-000","logradouro":"Praça da Sé","complemento":"lado ímpar","bairro":"Sé","localidade":"São Paulo","uf":"SP","ibge":"3550308"}""";
    private const string BrasilApiJson = """{"cep":"01001000","state":"SP","city":"São Paulo","neighborhood":"Sé","street":"Praça da Sé","service":"viacep"}""";
    private static readonly CepAddress SeAddress = new("01001000", "SP", "São Paulo", "Sé", "Praça da Sé");

    [Fact]
    public async Task AViaCepAddressDropsTheHyphenAndAnySeparatorIsRemovedFromTheInput()
    {
        using var script = new Script(Script.Reply(200, ViaCepJson));
        CepAddress? address = await Cep.GetAddressInfoAsync("01.001 000", null, script.Http);
        Assert.Equal("https://viacep.com.br/ws/01001000/json/", script.Uris[0]);
        Assert.Equal(SeAddress, address);
    }

    [Fact]
    public async Task ABrasilApiAddressTakesItsStateAsTheUf()
    {
        using var script = new Script(Script.Reply(200, BrasilApiJson));
        CepAddress? address = await Cep.GetAddressInfoAsync("01001000", new Cep.GetAddressInfoOptions { Provider = Provider.BrasilApi }, script.Http);
        Assert.Equal("https://brasilapi.com.br/api/cep/v2/01001000", script.Uris[0]);
        Assert.Equal(SeAddress, address);
    }

    [Fact]
    public async Task AViaCepErroTrueIsNoneAsTextOrAsABoolean()
    {
        using var text = new Script(Script.Reply(200, """{"erro": "true"}"""));
        Assert.Null(await Cep.GetAddressInfoAsync("99999999", null, text.Http));

        using var boolean = new Script(Script.Reply(200, """{"erro": true}"""));
        Assert.Null(await Cep.GetAddressInfoAsync("99999999", null, boolean.Http));
    }

    [Theory]
    [InlineData("\"false\"")]
    [InlineData("1")]
    public async Task AViaCepErroThatIsNotTrueDoesNotMakeANone(string erro)
    {
        using var script = new Script(Script.Reply(200, $$"""{"erro":{{erro}},"cep":"01001-000","logradouro":"Praça da Sé","bairro":"Sé","localidade":"São Paulo","uf":"SP"}"""));
        Assert.Equal(SeAddress, await Cep.GetAddressInfoAsync("01001000", null, script.Http));
    }

    [Fact]
    public async Task ANotFoundOrABodyOutsideTheShapeIsNotAnAddress()
    {
        using var notFound = new Script(Script.Reply(404, ""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync("01001000", null, notFound.Http));
        Assert.Equal(ApiErrorKind.NotFound, error.Kind);

        using var list = new Script(Script.Reply(200, "[]"));
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync("01001000", null, list.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);

        using var text = new Script(Script.Reply(200, "not json"));
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync("01001000", null, text.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);

        using var noCep = new Script(Script.Reply(200, """{"cep":"0100-100","state":"SP","city":"a","neighborhood":"b","street":"c"}"""));
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync("01001000", new Cep.GetAddressInfoOptions { Provider = Provider.BrasilApi }, noCep.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task ABrasilApi404IsNoneAndA400IsUpstreamForTheCep()
    {
        var brasilApi = new Cep.GetAddressInfoOptions { Provider = Provider.BrasilApi };
        using var notFound = new Script(Script.Reply(404, """{"name":"CepPromiseError"}"""));
        Assert.Null(await Cep.GetAddressInfoAsync("99999990", brasilApi, notFound.Http));

        using var refused = new Script(Script.Reply(400, ""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync("01001000", brasilApi, refused.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task ACepErrorNamesItsFieldAndRule()
    {
        using var script = new Script();
        BrasilInterfaceApiException over = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync(new string('1', 257), (Cep.GetAddressInfoOptions?)null, script.Http));
        Assert.Equal("cep", over.Field);
        Assert.Equal("cep.R1", over.Rule);

        BrasilInterfaceApiException short7 = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync("1234567", (Cep.GetAddressInfoOptions?)null, script.Http));
        Assert.Equal("cep", short7.Field);
        Assert.Equal("cep.R1", short7.Rule);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task TheCapCountsCodePointsBeforeTrimAndANullCepIsNotOverIt()
    {
        using var fake = new Script(Script.Reply(200, """{"cep":"01001000","uf":"SP","localidade":"a","bairro":"b","logradouro":"c"}"""));
        Assert.NotNull(await Cep.GetAddressInfoAsync("01001-000" + new string('\u3000', 247), (Cep.GetAddressInfoOptions?)null, fake.Http));

        BrasilInterfaceApiException over = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync("01001-000" + new string('\u3000', 248), (Cep.GetAddressInfoOptions?)null, fake.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, over.Kind);
        Assert.Equal("cep.R1", over.Rule);

        BrasilInterfaceApiException missing = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync((string?)null, (Cep.GetAddressInfoOptions?)null, fake.Http));
        Assert.Equal("C-NORM-1", missing.Rule);
    }

    [Fact]
    public async Task AClientOptionsBaseUrlIsTheHostOfTheCall()
    {
        using var script = new Script(Script.Reply(200, ViaCepJson));
        HttpClient original = Http.Shared;
        Http.Shared = script.Http;
        try
        {
            await Cep.GetAddressInfoAsync("01001000", new ClientOptions { BaseUrl = new Uri("https://proxy.example/") }).ConfigureAwait(true);
        }
        finally
        {
            Http.Shared = original;
        }

        Assert.Equal("https://proxy.example/ws/01001000/json/", script.Uris[0]);
    }

    [Fact]
    public async Task ClientOptionsAloneCompileAndReachTheSameChecks()
    {
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync("abc", (ClientOptions?)null));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);

        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync("abc", new ClientOptions { Timeout = TimeSpan.FromSeconds(5) }));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
    }

    [Fact]
    public async Task AGivenBaseUrlAppliesToTheChosenProvider()
    {
        var proxy = new Uri("https://proxy.example/root/");
        using var viaCep = new Script(Script.Reply(200, ViaCepJson));
        await Cep.GetAddressInfoAsync("01001000", new Cep.GetAddressInfoOptions { BaseUrl = proxy }, viaCep.Http);
        Assert.Equal("https://proxy.example/root/ws/01001000/json/", viaCep.Uris[0]);

        using var brasilApi = new Script(Script.Reply(200, BrasilApiJson));
        await Cep.GetAddressInfoAsync("01001000", new Cep.GetAddressInfoOptions { BaseUrl = proxy, Provider = Provider.BrasilApi }, brasilApi.Http);
        Assert.Equal("https://proxy.example/root/api/cep/v2/01001000", brasilApi.Uris[0]);
    }

    [Fact]
    public async Task ABadCepOrProviderIsCheckedBeforeAnyRequest()
    {
        using var script = new Script();
        foreach ((string? cep, string rule) in new (string?, string)[] { (null, "C-NORM-1"), ("1310100", "cep.R1"), ("0131a100", "cep.R3"), ("01001\t000", "cep.R2") })
        {
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync(cep, null, script.Http));
            Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
            Assert.Equal(rule, error.Rule);
        }

        BrasilInterfaceApiException provider = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync("01001000", new Cep.GetAddressInfoOptions { Provider = (Provider)99 }, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, provider.Kind);
        Assert.Equal("provider", provider.Field);
        Assert.Equal("cep.R23", provider.Rule);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task ALoneSurrogateInCityOrStreetIsInvalidInputBeforeAnyRequest()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetInfoByAddressAsync("SP", "S" + (char)0xD800 + "ao", "Paulista", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("city", error.Field);
        Assert.Equal("C-NORM-1", error.Rule);

        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetInfoByAddressAsync("SP", "Sao", (char)0xDC00 + "Paulista", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("street", error.Field);

        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetInfoByAddressAsync("SP", "Sao" + (char)0xD800, "Paulista", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("city", error.Field);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AMissingCityIsInvalidInputBeforeAnyRequest()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetInfoByAddressAsync("SP", null, "Paulista", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("city", error.Field);
        Assert.Equal("C-NORM-1", error.Rule);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task ANullCepIsInvalidInputBeforeAnyRequest()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync(null, null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("cep", error.Field);
        Assert.Equal("C-NORM-1", error.Rule);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AValidSurrogatePairInCityIsText()
    {
        using var script = new Script(Script.Reply(200, "[]"));
        Assert.Empty(await Cep.GetInfoByAddressAsync("SP", "Sao" + (char)0xD83D + (char)0xDE00, "Paulista", null, script.Http));
    }

    [Fact]
    public async Task AProviderGivenAsClientOptionsKeepsIt()
    {
        ClientOptions options = new Cep.GetAddressInfoOptions { Provider = (Provider)99 };
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Cep.GetAddressInfoAsync("01001000", options, CancellationToken.None));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("provider", error.Field);
    }
}
