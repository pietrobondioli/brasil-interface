using Xunit;

namespace BrasilInterface.Apis.Tests;

/// <summary>The brasilApi functions on a scripted transport: the URLs, the replies and the errors of each rule (brasilApi.R1 to R20).</summary>
public class BrasilApiTests
{
    private const string CnpjJson = """{"cnpj":"00344163000191","razao_social":"EMPRESA EXEMPLO SA","nome_fantasia":"","descricao_situacao_cadastral":"ATIVA","data_inicio_atividade":null,"municipio":"BRASILIA","uf":"DF","cep":"70000000"}""";
    private const string CptecJson = """{"cidade":"SAO PAULO","estado":"SP","atualizado_em":"2026-12-22","clima":[{"data":"2026-12-22","condicao":"pn","condicao_desc":"Sol","min":18,"max":30,"indice_uv":10},{"data":"2026-12-23","condicao":"c","condicao_desc":"Chuva","min":null,"max":null,"indice_uv":1}]}""";

    [Fact]
    public async Task CnpjReadsTheRecordAndStripsTheSeparators()
    {
        using var script = new Script(Script.Reply(200, CnpjJson));
        CnpjInfo info = await BrasilApi.CnpjAsync("00.344.163/0001-91", null, script.Http);
        Assert.Equal("https://brasilapi.com.br/api/cnpj/v1/00344163000191", script.Uris[0]);
        Assert.Equal(new CnpjInfo("00344163000191", "EMPRESA EXEMPLO SA", "", "ATIVA", null, "BRASILIA", "DF", "70000000"), info);
    }

    [Fact]
    public async Task AnInvalidCnpjIsInvalidArgumentBeforeAnyRequest()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.CnpjAsync("0000000000A100", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("cnpj", error.Field);
        Assert.Equal("brasilApi.R3", error.Rule);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AServiceRefusalIsInvalidInputNamingTheFieldAndTheRule()
    {
        using var script = new Script(Script.Reply(400, ""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.CnpjAsync("00000000000100", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("cnpj", error.Field);
        Assert.Equal("brasilApi.R3", error.Rule);
        Assert.Single(script.Uris);
    }

    [Fact]
    public async Task ABanksReplyIsSortedByIspbAndKeepsANullCode()
    {
        using var script = new Script(Script.Reply(200, """[{"ispb":"00000001","name":"B","code":null,"fullName":"Banco B"},{"ispb":"00000000","name":"A","code":1,"fullName":"Banco A"}]"""));
        IReadOnlyList<Bank> banks = await BrasilApi.BanksAsync(null, script.Http);
        Assert.Equal(new[] { new Bank("00000000", "A", 1, "Banco A"), new Bank("00000001", "B", null, "Banco B") }, banks);
        Assert.Equal("https://brasilapi.com.br/api/banks/v1", script.Uris[0]);
    }

    [Fact]
    public async Task ANonListBodyIsUpstream()
    {
        using var script = new Script(Script.Reply(200, "{}"));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.BanksAsync(null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task ADddNotFoundIsNoneAndARefusalIsInvalidInput()
    {
        using var none = new Script(Script.Reply(404, ""));
        Assert.Null(await BrasilApi.DddAsync("10", null, none.Http));

        using var found = new Script(Script.Reply(200, """{"state":"SP","cities":["SAO PAULO","OSASCO"]}"""));
        DddInfo? area = await BrasilApi.DddAsync("11", null, found.Http);
        Assert.Equal("SP", area?.State);
        Assert.Equal("https://brasilapi.com.br/api/ddd/v1/11", found.Uris[0]);
        string[] cities = ["SAO PAULO", "OSASCO"];
        Assert.Equal(cities, area?.Cities);

        using var refused = new Script(Script.Reply(400, ""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.DddAsync("00", null, refused.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("ddd", error.Field);
        Assert.Equal("brasilApi.R6", error.Rule);

        using var nothing = new Script();
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.DddAsync("1", null, nothing.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("brasilApi.R6", error.Rule);
    }

    [Fact]
    public async Task HolidaysAreSortedByDateThenNameAndTheYearIsChecked()
    {
        using var script = new Script(Script.Reply(200, """[{"date":"2026-12-25","name":"Natal","type":"national"},{"date":"2026-01-01","name":"Confraternizacao","type":"national"},{"date":"2026-01-01","name":"Ano","type":"national"}]"""));
        IReadOnlyList<Holiday> holidays = await BrasilApi.HolidaysAsync(2026, null, script.Http);
        string[] names = ["Ano", "Confraternizacao", "Natal"];
        Assert.Equal(names, holidays.Select(h => h.Name));
        Assert.Equal("https://brasilapi.com.br/api/feriados/v1/2026", script.Uris[0]);

        using var nothing = new Script();
        foreach (long year in new long[] { 1899, 2200 })
        {
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.HolidaysAsync(year, null, nothing.Http));
            Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
            Assert.Equal("year", error.Field);
            Assert.Equal("brasilApi.R8", error.Rule);
        }

        using var edges = new Script(Script.Reply(200, "[]"), Script.Reply(200, "[]"));
        await BrasilApi.HolidaysAsync(1900, null, edges.Http);
        await BrasilApi.HolidaysAsync(2199, null, edges.Http);
        string[] yearUrls = ["https://brasilapi.com.br/api/feriados/v1/1900", "https://brasilapi.com.br/api/feriados/v1/2199"];
        Assert.Equal(yearUrls, edges.Uris);

        using var missing = new Script(Script.Reply(404, ""));
        BrasilInterfaceApiException notFound = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.HolidaysAsync(2199, null, missing.Http));
        Assert.Equal(ApiErrorKind.NotFound, notFound.Kind);
    }

    [Fact]
    public async Task FipeBrandsAreSortedByCode()
    {
        using var script = new Script(Script.Reply(200, """[{"valor":"002","nome":"Audi"},{"valor":"001","nome":"Acura"}]"""));
        IReadOnlyList<FipeBrand> brands = await BrasilApi.FipeAsync(null, script.Http);
        Assert.Equal(new[] { new FipeBrand("001", "Acura"), new FipeBrand("002", "Audi") }, brands);
    }

    [Fact]
    public async Task AnIsbnIsNormalisedWithItsCheckCharacterInUpperCase()
    {
        using var script = new Script(Script.Reply(200, """{"isbn":"9780804429573","title":"T","subtitle":"S","authors":["A"],"publisher":null,"year":2008,"extra":1}"""));
        IsbnBook book = await BrasilApi.IsbnAsync("080442957x", null, script.Http);
        Assert.Equal("https://brasilapi.com.br/api/isbn/v1/080442957X", script.Uris[0]);
        Assert.Equal("9780804429573", book.Isbn);
        Assert.Equal("T", book.Title);
        Assert.Equal("S", book.Subtitle);
        string[] authors = ["A"];
        Assert.Equal(authors, book.Authors);
        Assert.Null(book.Publisher);
        Assert.Equal(2008, book.Year);
    }

    [Fact]
    public async Task AnIsbnOfTheWrongFormIsInvalidArgumentAndARefusalIsInvalidInput()
    {
        using var nothing = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.IsbnAsync("12345", null, nothing.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("isbn", error.Field);
        Assert.Equal("brasilApi.R11", error.Rule);

        using var refused = new Script(Script.Reply(400, ""));
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.IsbnAsync("9780306406157", null, refused.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("isbn", error.Field);
        Assert.Equal("brasilApi.R11", error.Rule);
    }

    [Fact]
    public async Task AnIsbnWithSpacesOrHyphensIsSentWithoutThem()
    {
        using var script = new Script(Script.Reply(200, """{"isbn":"9780804429573","title":"T","subtitle":"S","authors":["A"],"publisher":null,"year":2008,"extra":1}"""));
        await BrasilApi.IsbnAsync("978-0 8044-2957 3", null, script.Http);
        Assert.Equal("https://brasilapi.com.br/api/isbn/v1/9780804429573", script.Uris[0]);
    }

    [Fact]
    public async Task AnNcmCodeLosesItsDotsAndAnUnknownCodeIsNone()
    {
        using var script = new Script(Script.Reply(200, """{"codigo":"8471.30.12","descricao":"<p>Laptops</p>","data_inicio":"1995-01-01","data_fim":"9999-12-31","tipo_ato":"x"}"""));
        NcmCode? code = await BrasilApi.NcmAsync("8471.30.12", null, script.Http);
        Assert.Equal(new NcmCode("84713012", "<p>Laptops</p>", "1995-01-01", "9999-12-31"), code);
        Assert.Equal("https://brasilapi.com.br/api/ncm/v1/84713012", script.Uris[0]);

        using var none = new Script(Script.Reply(404, ""));
        Assert.Null(await BrasilApi.NcmAsync("85176231", null, none.Http));
    }

    [Fact]
    public async Task PixParticipantsAreSortedByIspb()
    {
        using var script = new Script(Script.Reply(200, """[{"ispb":"2","nome":"N2","nome_reduzido":"R2","modalidade_participacao":"D","tipo_participacao":"PDM","inicio_operacao":null},{"ispb":"1","nome":"N1","nome_reduzido":"R1","modalidade_participacao":"D","tipo_participacao":"PDM","inicio_operacao":"2020-01-01"}]"""));
        IReadOnlyList<PixParticipant> people = await BrasilApi.PixParticipantsAsync(null, script.Http);
        string[] ispbs = ["1", "2"];
        Assert.Equal(ispbs, people.Select(p => p.Ispb));
        Assert.Equal("2020-01-01", people[0].StartedOn);
        Assert.Null(people[1].StartedOn);
    }

    [Fact]
    public async Task ADomainIsLowerCasedAndAvailabilityFollowsTheStatus()
    {
        using var script = new Script(Script.Reply(200, """{"fqdn":"google.com.br","status":"REGISTERED"}"""));
        DomainAvailability taken = await BrasilApi.RegistroBrAvailabilityAsync("GOOGLE.com.br", null, script.Http);
        Assert.Equal(new DomainAvailability("google.com.br", false), taken);
        Assert.Equal("https://brasilapi.com.br/api/registrobr/v1/google.com.br", script.Uris[0]);

        using var free = new Script(Script.Reply(200, """{"fqdn":"x.com.br","status":"AVAILABLE"}"""));
        Assert.True((await BrasilApi.RegistroBrAvailabilityAsync("x.com.br", null, free.Http)).Available);

        using var other = new Script(Script.Reply(200, """{"fqdn":"x.com.br","status":"HELD"}"""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.RegistroBrAvailabilityAsync("x.com.br", null, other.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task ADomainThatIsNotABrNameOrIsTooLongIsInvalidArgument()
    {
        using var nothing = new Script();
        foreach (string domain in new[] { "exemplo.com", new string('a', 251) + ".br", "ex\rmplo.com.br" })
        {
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.RegistroBrAvailabilityAsync(domain, null, nothing.Http));
            Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
            Assert.Equal("domain", error.Field);
            Assert.Equal("brasilApi.R16", error.Rule);
        }
    }

    [Fact]
    public async Task RatesKeepTheirDecimalFormAndAnExponentIsUpstream()
    {
        using var script = new Script(Script.Reply(200, """[{"nome":"Selic","valor":13.75},{"nome":"CDI","valor":13},{"nome":"Juros","valor":13.50}]"""));
        IReadOnlyList<Rate> rates = await BrasilApi.RatesAsync(null, script.Http);
        Assert.Equal(new[] { new Rate("CDI", "13"), new Rate("Juros", "13.5"), new Rate("Selic", "13.75") }, rates);

        using var exponent = new Script(Script.Reply(200, """[{"nome":"X","valor":1e5}]"""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.RatesAsync(null, exponent.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);

        using var text = new Script(Script.Reply(200, """[{"nome":"X","valor":"13.75"}]"""));
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.RatesAsync(null, text.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task A400WithoutARefusalIsUpstream()
    {
        using var script = new Script(Script.Reply(400, ""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.RatesAsync(null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
        Assert.Equal("C-ERR-2", error.Rule);
    }

    [Fact]
    public async Task ACptecForecastKeepsTheDaysAndItsNullTemperatures()
    {
        using var script = new Script(Script.Reply(200, CptecJson));
        CptecForecast? forecast = await BrasilApi.CptecAsync(244, null, script.Http);
        Assert.Equal("https://brasilapi.com.br/api/cptec/v1/clima/previsao/244", script.Uris[0]);
        Assert.Equal(("SAO PAULO", "SP", "2026-12-22"), (forecast?.City, forecast?.State, forecast?.UpdatedOn));
        Assert.Equal(
            new[] { new CptecDay("2026-12-22", "Sol", 18, 30), new CptecDay("2026-12-23", "Chuva", null, null) },
            forecast?.Days);
    }

    [Fact]
    public async Task ACptecCityNotFoundIsNoneAndACityIdOutOfRangeIsInvalidArgument()
    {
        using var none = new Script(Script.Reply(404, ""));
        Assert.Null(await BrasilApi.CptecAsync(99999999, null, none.Http));

        using var nothing = new Script();
        foreach (long cityId in new long[] { 0, 9007199254740992 })
        {
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.CptecAsync(cityId, null, nothing.Http));
            Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
            Assert.Equal("cityId", error.Field);
            Assert.Equal("brasilApi.R19", error.Rule);
        }
    }

    [Theory]
    [InlineData("""{"condicao":"pn","condicao_desc":"Sol","data":"2026-12-22","min":"18","max":30}""")]
    [InlineData("""{"condicao":"pn","condicao_desc":"Sol","data":"2026-12-22","min":1.5,"max":30}""")]
    [InlineData("""{"condicao":"pn","condicao_desc":"Sol","data":"2026-12-22","min":9007199254740992,"max":30}""")]
    [InlineData("""{"condicao":"pn","condicao_desc":"Sol","data":"2026-12-22","min":-9007199254740992,"max":30}""")]
    public async Task ATemperatureThatIsNotAWholeSafeNumberIsUpstream(string day)
    {
        using var script = new Script(Script.Reply(200, $$"""{"cidade":"X","estado":"SP","atualizado_em":"2026-12-22","clima":[{{day}}]}"""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.CptecAsync(244, null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task ANonJsonReplyIsUpstream()
    {
        using var script = new Script(Script.Reply(200, "not json"));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.FipeAsync(null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task ATextThatIsNotValidUtf8IsInvalidInputBeforeAnyRequest()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.CnpjAsync("0000000000" + (char)0xD800 + "11", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("C-NORM-1", error.Rule);

        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.DddAsync("1" + (char)0xD800, null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("ddd", error.Field);

        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.RegistroBrAvailabilityAsync("exemplo" + (char)0xD800 + ".br", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidInput, error.Kind);
        Assert.Equal("domain", error.Field);
        Assert.Equal("C-NORM-1", error.Rule);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AReplyWithTheWrongDigitCountIsUpstream()
    {
        using var isbn = new Script(Script.Reply(200, """{"isbn":"8535902775","title":"T","subtitle":null,"authors":["A"],"publisher":null,"year":null}"""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.IsbnAsync("8535902775", null, isbn.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);

        using var ncm = new Script(Script.Reply(200, """{"codigo":"8471301","descricao":"D","data_inicio":"2000-01-01","data_fim":"9999-12-31"}"""));
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.NcmAsync("84713012", null, ncm.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);

        using var cnpj = new Script(Script.Reply(200, CnpjJson.Replace("\"70000000\"", "\"1234567\"", StringComparison.Ordinal)));
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.CnpjAsync("00344163000191", null, cnpj.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);

        using var letter = new Script(Script.Reply(200, CnpjJson.Replace("\"70000000\"", "\"7007390x\"", StringComparison.Ordinal)));
        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.CnpjAsync("00344163000191", null, letter.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task AnNcmCodeThatIsNotEightDigitsIsInvalidArgumentBeforeAnyRequest()
    {
        using var script = new Script();
        foreach (string code in new[] { "84713O12", "1234567", "8471.30.1" })
        {
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.NcmAsync(code, null, script.Http));
            Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
            Assert.Equal("code", error.Field);
            Assert.Equal("brasilApi.R13", error.Rule);
        }

        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AnIsbnWithHyphensIsSentWithoutThem()
    {
        using var script = new Script(Script.Reply(200, """{"isbn":"9788535902778","title":"T","subtitle":null,"authors":["A"],"publisher":null,"year":null}"""));
        IsbnBook book = await BrasilApi.IsbnAsync("85-359-0277-5", null, script.Http);
        Assert.Equal("https://brasilapi.com.br/api/isbn/v1/8535902775", script.Uris[0]);
        Assert.Equal("9788535902778", book.Isbn);
    }

    [Fact]
    public async Task ATextOver256CodePointsIsInvalidArgumentBeforeAnyRequest()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.CnpjAsync(new string('0', 257), null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("cnpj", error.Field);
        Assert.Equal("brasilApi.R3", error.Rule);

        error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.RegistroBrAvailabilityAsync(new string('a', 300) + ".br", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("domain", error.Field);
        Assert.Equal("brasilApi.R16", error.Rule);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task ADomainOf253CharactersIsAcceptedAnd254IsNot()
    {
        string label = new string('a', 63);
        string longest = $"{label}.{label}.{label}.{new string('a', 58)}.br";
        string tooLong = $"{label}.{label}.{label}.{new string('a', 59)}.br";
        using var script = new Script(Script.Reply(200, """{"fqdn":"x.com.br","status":"AVAILABLE"}"""));
        await BrasilApi.RegistroBrAvailabilityAsync(longest, null, script.Http);
        Assert.Equal("https://brasilapi.com.br/api/registrobr/v1/" + longest, script.Uris[0]);

        using var nothing = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BrasilApi.RegistroBrAvailabilityAsync(tooLong, null, nothing.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("brasilApi.R16", error.Rule);
    }

    [Fact]
    public async Task EveryUpperCaseLetterOfADomainIsLowerCased()
    {
        using var script = new Script(Script.Reply(200, """{"fqdn":"az.com.br","status":"AVAILABLE"}"""));
        await BrasilApi.RegistroBrAvailabilityAsync("AZ.Com.br", null, script.Http);
        Assert.Equal("https://brasilapi.com.br/api/registrobr/v1/az.com.br", script.Uris[0]);
    }

    [Fact]
    public async Task TheSafeIntegerLimitsAreKeptAsTemperatures()
    {
        using var script = new Script(Script.Reply(200, """{"cidade":"X","estado":"SP","atualizado_em":"2026-12-22","clima":[{"data":"2026-12-22","condicao":"pn","condicao_desc":"Sol","min":-9007199254740991,"max":9007199254740991}]}"""));
        CptecForecast? forecast = await BrasilApi.CptecAsync(244, null, script.Http);
        Assert.Equal(new CptecDay("2026-12-22", "Sol", -9007199254740991, 9007199254740991), forecast?.Days[0]);
    }
}
