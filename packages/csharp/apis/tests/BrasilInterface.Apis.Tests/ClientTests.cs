using System.Diagnostics;
using System.Globalization;
using System.Net;
using System.Net.Sockets;
using System.Text;
using Xunit;

namespace BrasilInterface.Apis.Tests;

/// <summary>The client rules (C-NET-1 to C-NET-6) on a scripted transport, plus one real socket that answers with a redirect.</summary>
public class ClientTests
{
    private const string StateJson = """{"id":35,"sigla":"SP","nome":"São Paulo","regiao":{"id":3,"sigla":"SE","nome":"Sudeste"}}""";
    private const string MunicipalityJson = """{"id":3550308,"nome":"São Paulo","regiao-imediata":{"regiao-intermediaria":{"UF":{"sigla":"SP"}}}}""";
    private const string CnaeJson = """{"id":4929902,"descricao":"Transporte rodoviário","classe":{"id":4922},"observacoes":["a","b"]}""";

    private static ClientOptions At(string root) => new() { BaseUrl = new Uri(root) };

    [Fact]
    public async Task TheDefaultRootsAreTheServicesThemselves()
    {
        using var bcb = new Script(Script.Reply(200, "[]"));
        await BcbSgs.GetSeriesAsync(433, "2024-01-01", "2024-01-01", null, bcb.Http);
        Assert.Equal(
            "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2024&dataFinal=01/01/2024",
            bcb.Uris[0]);

        using var ibge = new Script(Script.Reply(200, "[]"));
        await Ibge.ListStatesAsync(null, ibge.Http);
        Assert.Equal("https://servicodados.ibge.gov.br/api/v1/localidades/estados", ibge.Uris[0]);
    }

    [Fact]
    public async Task OneFinalSlashOfTheBaseUrlIsDropped()
    {
        using var script = new Script(Script.Reply(200, "[]"));
        await Ibge.ListRegionsAsync(At("http://h.test/root/"), script.Http);
        Assert.Equal("http://h.test/root/api/v1/localidades/regioes", script.Uris[0]);
    }

    [Fact]
    public async Task TheUserAgentIsTheDefaultUnlessGiven()
    {
        using var script = new Script(Script.Reply(200, "[]"), Script.Reply(200, "[]"));
        await Ibge.ListRegionsAsync(null, script.Http);
        await Ibge.ListRegionsAsync(new ClientOptions { UserAgent = "tool/1.2" }, script.Http);
        Assert.Equal("brasil-interface/0.1.0,tool/1.2", string.Join(",", script.Agents));
    }

    [Fact]
    public async Task ATimeoutOfZeroIsRefusedBeforeAnyRequest()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(
            () => Ibge.ListRegionsAsync(new ClientOptions { Timeout = TimeSpan.Zero }, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal(("timeout", "C-NET-2"), (error.Field, error.Rule));
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AVeryLongTimeoutIsClampedNotOverflowed()
    {
        using var script = new Script(Script.Reply(200, "[]"));
        Assert.Empty(await Ibge.ListRegionsAsync(new ClientOptions { Timeout = TimeSpan.MaxValue }, script.Http));
    }

    [Fact]
    public async Task ATimeoutIsRetriedTwiceThenRaised()
    {
        using var script = new Script(Script.Hang(), Script.Hang(), Script.Hang());
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(
            () => Ibge.ListRegionsAsync(new ClientOptions { Timeout = TimeSpan.FromMilliseconds(50) }, script.Http));
        Assert.Equal(ApiErrorKind.Timeout, error.Kind);
        Assert.Equal(3, script.Uris.Count);
    }

    [Fact]
    public async Task ANetworkFailureIsRetriedTwiceThenRaised()
    {
        using var script = new Script(
            Script.Fail(new HttpRequestException("refused")),
            Script.Fail(new HttpRequestException("refused")),
            Script.Fail(new HttpRequestException("refused")));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListRegionsAsync(null, script.Http));
        Assert.Equal(ApiErrorKind.Network, error.Kind);
        Assert.Equal("C-ERR-2", error.Rule);
        Assert.Equal(3, script.Uris.Count);
    }

    [Fact]
    public async Task A503ThenAReplyIsRetried()
    {
        using var script = new Script(Script.Reply(503, ""), Script.Reply(200, "[]"));
        Assert.Empty(await Ibge.ListRegionsAsync(null, script.Http));
        Assert.Equal(2, script.Uris.Count);
    }

    [Fact]
    public async Task RetryStatusesGiveUpAfterTwoRetries()
    {
        using var script = new Script(Script.Reply(502, ""), Script.Reply(503, ""), Script.Reply(504, ""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListRegionsAsync(null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
        Assert.Equal(3, script.Uris.Count);
    }

    [Fact]
    public async Task AnyOtherStatusIsUpstreamAtOnce()
    {
        using var script = new Script(Script.Reply(500, ""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListRegionsAsync(null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
        Assert.Equal("C-ERR-2", error.Rule);
        Assert.Single(script.Uris);
    }

    [Fact]
    public async Task A404IsNotFoundForAListButNoneForAOneRecordLookup()
    {
        using var states = new Script(Script.Reply(404, ""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListStatesAsync(null, states.Http));
        Assert.Equal(ApiErrorKind.NotFound, error.Kind);
        Assert.Equal("C-ERR-2", error.Rule);

        using var municipality = new Script(Script.Reply(200, "[]"));
        Assert.Null(await Ibge.GetMunicipalityAsync("3550308", null, municipality.Http));
    }

    [Fact]
    public async Task ATooManyRequestsCarriesItsWait()
    {
        var cases = new (string Header, TimeSpan? Wait)[]
        {
            ("7", TimeSpan.FromSeconds(7)),
            ("Thu, 01 Jan 2015 00:00:00 GMT", TimeSpan.Zero),
            ("soon", null),
            ("", null),
        };
        foreach ((string header, TimeSpan? wait) in cases)
        {
            using var script = new Script(Script.Reply(429, "", ("Retry-After", header)));
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListRegionsAsync(null, script.Http));
            Assert.Equal(ApiErrorKind.RateLimited, error.Kind);
            Assert.Equal("C-ERR-2", error.Rule);
            Assert.Single(script.Uris);
            Assert.Equal(wait, error.RetryAfter);
        }
    }

    [Fact]
    public async Task AnHttpDateInTheFutureGivesTheWait()
    {
        string inAnHour = DateTimeOffset.UtcNow.AddHours(1).ToString("ddd, dd MMM yyyy HH:mm:ss 'GMT'", CultureInfo.InvariantCulture);
        using var script = new Script(Script.Reply(429, "", ("Retry-After", inAnHour)));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListRegionsAsync(null, script.Http));
        Assert.True(error.RetryAfter is { } wait && wait > TimeSpan.FromMinutes(59) && wait <= TimeSpan.FromHours(1));
    }

    [Fact]
    public async Task AMissingRetryAfterGivesNoWait()
    {
        using var script = new Script(Script.Reply(429, ""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListRegionsAsync(null, script.Http));
        Assert.Null(error.RetryAfter);
    }

    [Theory]
    [InlineData("7", 7)]
    [InlineData(" \t7\t ", 7)]
    [InlineData("Sun, 06 Nov 1994 08:49:37 GMT", 0)]
    [InlineData("\tSunday, 06-Nov-94 08:49:37 GMT ", 0)]
    [InlineData("Sun Nov  6 08:49:37 1994", 0)]
    public void ARetryAfterInAnyFormIsItsWait(string header, int seconds)
    {
        Assert.Equal(TimeSpan.FromSeconds(seconds), Http.RetryAfterOf(header));
    }

    [Theory]
    [InlineData("soon")]
    [InlineData("")]
    [InlineData("Sun, 31 Feb 2027 08:49:37 GMT")]
    [InlineData("Sun, 06 Mai 1994 08:49:37 GMT")]
    [InlineData("Sun, 06 Nov 1994 25:00:00 GMT")]
    [InlineData("Sun, 06 Nov 1994 08:49:37")]
    public void TextInNoFormOfRetryAfterGivesNoWait(string header)
    {
        Assert.Null(Http.RetryAfterOf(header));
    }

    [Fact]
    public void ALongDelayInSecondsIsNoWait()
    {
        Assert.Null(Http.RetryAfterOf("99999999999999999999"));
    }

    [Fact]
    public void ATwoDigitYearIsThisCenturyUnlessThatIsOver50YearsAhead()
    {
        DateTime now = DateTime.UtcNow;
        string twoDaysOn = now.AddDays(2).ToString("dddd, dd-MMM-yy HH:mm:ss 'GMT'", CultureInfo.InvariantCulture);
        Assert.True(Http.RetryAfterOf(twoDaysOn) is { } wait && wait > TimeSpan.FromDays(1.9) && wait <= TimeSpan.FromDays(2));

        // Sixty years on reads as forty years back, which is in the past: the limit is 50 years ahead (C-NET-3).
        string sixtyYearsOn = now.AddYears(60).ToString("dddd, dd-MMM-yy HH:mm:ss 'GMT'", CultureInfo.InvariantCulture);
        Assert.Equal(TimeSpan.Zero, Http.RetryAfterOf(sixtyYearsOn));
    }

    [Fact]
    public async Task ReplyShapesThatAreNotTheDocumentedOnesAreUpstream()
    {
        string[] bodies =
        [
            "{}",
            "[1]",
            """[{"id":1.5,"sigla":"SP","nome":"x","regiao":{"id":3,"sigla":"SE","nome":"y"}}]""",
            """[{"id":35,"sigla":"SP","nome":"x"}]""",
            """[{"id":35,"sigla":1,"nome":"x","regiao":{"id":3,"sigla":"SE","nome":"y"}}]""",
            "not json",
        ];
        foreach (string body in bodies)
        {
            using var script = new Script(Script.Reply(200, body));
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListStatesAsync(null, script.Http));
            Assert.Equal(ApiErrorKind.Upstream, error.Kind);
            Assert.Equal("C-ERR-2", error.Rule);
        }
    }

    [Fact]
    public async Task AnIdAsTextIsAcceptedAndANumberIsItsText()
    {
        using var script = new Script(Script.Reply(200, """[{"id":"35","sigla":"SP","nome":"x","regiao":{"id":3,"sigla":"SE","nome":"y"}}]"""));
        IReadOnlyList<State> states = await Ibge.ListStatesAsync(null, script.Http);
        Assert.Equal("35", string.Join(",", states.Select(s => s.IbgeCode)));
        Assert.Equal("3", states[0].Region.IbgeCode);
    }

    [Fact]
    public async Task StatesAreSortedByUfAndRegionsByCode()
    {
        using var script = new Script(
            Script.Reply(200, "[" + StateJson.Replace("\"SP\"", "\"RJ\"", StringComparison.Ordinal) + "," + StateJson + "]"),
            Script.Reply(200, """[{"id":2,"sigla":"N","nome":"Norte"},{"id":1,"sigla":"CO","nome":"Centro-Oeste"}]"""));
        Assert.Equal("RJ,SP", string.Join(",", (await Ibge.ListStatesAsync(null, script.Http)).Select(s => s.Uf)));
        Assert.Equal("CO,N", string.Join(",", (await Ibge.ListRegionsAsync(null, script.Http)).Select(r => r.Code)));
    }

    [Fact]
    public async Task MunicipalitiesOfAUfAreReadUnderTheImmediateRegion()
    {
        using var script = new Script(Script.Reply(200, "[" + MunicipalityJson + "]"));
        IReadOnlyList<Municipality> list = await Ibge.ListMunicipalitiesAsync("sp", null, script.Http);
        Assert.Equal(new Municipality("3550308", "São Paulo", "SP"), list[0]);
        Assert.EndsWith("/estados/SP/municipios", script.Uris[0], StringComparison.Ordinal);
    }

    [Fact]
    public async Task AMunicipalityWithoutItsImmediateRegionIsUpstream()
    {
        using var script = new Script(Script.Reply(200, """[{"id":3550308,"nome":"São Paulo"}]"""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListMunicipalitiesAsync("SP", null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task ABadUfOrCodeIsInvalidArgumentBeforeTheRequest()
    {
        foreach (string? uf in new string?[] { null, "SPP", "S1", "1S", "XX", "ſP" })
        {
            using var script = new Script();
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListMunicipalitiesAsync(uf, null, script.Http));
            Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
            Assert.Equal("C-NORM-9", error.Rule);
            Assert.Empty(script.Uris);
        }

        foreach (string code in new[] { "123", "35503O8" })
        {
            using var script = new Script();
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.GetCnaeAsync(code, null, script.Http));
            Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
            Assert.Equal("ibge.R2", error.Rule);
        }
    }

    [Fact]
    public async Task ACodeWithSpacesAroundItIsTrimmed()
    {
        using var script = new Script(Script.Reply(200, CnaeJson));
        CnaeSubclass? cnae = await Ibge.GetCnaeAsync(" 4929902 ", null, script.Http);
        Assert.EndsWith("/subclasses/4929902", script.Uris[0], StringComparison.Ordinal);
        Assert.Equal("a,b", string.Join(",", cnae!.Observations));
        Assert.Equal("4922", cnae.ClassCode);
    }

    [Fact]
    public async Task ACnaeWithAnObservationThatIsNotTextIsUpstream()
    {
        using var script = new Script(Script.Reply(200, """[{"id":4929902,"descricao":"x","classe":{"id":4922},"observacoes":[1]}]"""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.GetCnaeAsync("4929902", null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task BcbWindowsOfTenYearsAreRequestedInOrder()
    {
        using var script = new Script(Script.Reply(200, "[]"), Script.Reply(200, "[]"));
        Assert.Empty(await BcbSgs.GetSeriesAsync(433, "2010-01-01", "2025-06-30", null, script.Http));
        Assert.Equal(
            "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2010&dataFinal=31/12/2019|"
            + "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2020&dataFinal=30/06/2025",
            string.Join("|", script.Uris));
    }

    [Fact]
    public async Task ALeapDayAndTheLastYearsAreWindowedToo()
    {
        using var script = new Script(Script.Reply(200, "[]"), Script.Reply(200, "[]"), Script.Reply(200, "[]"));
        await BcbSgs.GetSeriesAsync(433, "2024-02-29", "2034-03-01", null, script.Http);
        await BcbSgs.GetSeriesAsync(433, "9990-01-01", "9999-12-31", null, script.Http);
        Assert.Equal(3, script.Uris.Count);
        Assert.Contains("dataInicial=29/02/2024&dataFinal=28/02/2034", script.Uris[0], StringComparison.Ordinal);
        Assert.Contains("dataInicial=01/01/9990&dataFinal=31/12/9999", script.Uris[2], StringComparison.Ordinal);
    }

    [Fact]
    public async Task BcbPointsAreSortedByDate()
    {
        using var script = new Script(Script.Reply(200, """[{"data":"02/01/2024","valor":"0.83"},{"data":"01/01/2024","valor":"-1.5"}]"""));
        IReadOnlyList<SeriesPoint> points = await BcbSgs.GetSeriesAsync(433, "2024-01-01", "2024-01-02", null, script.Http);
        Assert.Equal("2024-01-01=-1.5,2024-01-02=0.83", string.Join(",", points.Select(p => $"{p.Date}={p.Value}")));
    }

    [Fact]
    public async Task AnEmptySeriesAnswerOf404IsNoPoints()
    {
        using var script = new Script(Script.Reply(404, """{"erro":{"status":404}}"""), Script.Reply(404, """{"erro":{"status":404}}"""));
        Assert.Empty(await BcbSgs.GetSeriesAsync(433, "2024-01-01", "2024-01-01", null, script.Http));
        Assert.Empty(await BcbSgs.GetSeriesAsync(433, "2024-01-01", "2024-01-01", null, script.Http));
    }

    [Fact]
    public async Task A404WhoseErroIsAListIsNotFound()
    {
        using var script = new Script(Script.Reply(404, """{"erro":[]}"""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.GetSeriesAsync(433, "2024-01-01", "2024-01-01", null, script.Http));
        Assert.Equal((ApiErrorKind.NotFound, "bcbSgs.R7"), (error.Kind, error.Rule));
    }

    [Fact]
    public async Task A404WithoutAnErroIsNotFound()
    {
        using var script = new Script(Script.Reply(404, "[]"));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.GetSeriesAsync(433, "2024-01-01", "2024-01-01", null, script.Http));
        Assert.Equal(ApiErrorKind.NotFound, error.Kind);
        Assert.Equal("bcbSgs.R7", error.Rule);
    }

    [Theory]
    [InlineData("""{"data":"2024-01-01","valor":"1"}""")]
    [InlineData("""{"data":"31/02/2024","valor":"1"}""")]
    [InlineData("""{"data":"01/01/2024","valor":"x"}""")]
    [InlineData("""{"data":"01/01/2024"}""")]
    [InlineData("1")]
    public async Task ABcbPointOfAWrongShapeIsUpstream(string point)
    {
        using var script = new Script(Script.Reply(200, "[" + point + "]"));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.GetSeriesAsync(433, "2024-01-01", "2024-01-01", null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task ABcbReplyThatIsNotAListIsUpstream()
    {
        using var script = new Script(Script.Reply(200, "{}"));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.GetSeriesAsync(433, "2024-01-01", "2024-01-01", null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task BadBcbArgumentsAreRefusedBeforeAnyRequest()
    {
        using var script = new Script();
        BrasilInterfaceApiException code = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.GetSeriesAsync(0, "2024-01-01", "2024-01-01", null, script.Http));
        BrasilInterfaceApiException start = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.GetSeriesAsync(433, null, "2024-01-01", null, script.Http));
        BrasilInterfaceApiException order = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => BcbSgs.GetSeriesAsync(433, "2024-01-02", "2024-01-01", null, script.Http));
        Assert.Equal(ApiErrorKind.InvalidArgument, code.Kind);
        Assert.Equal(ApiErrorKind.InvalidInput, start.Kind);
        Assert.Equal(ApiErrorKind.InvalidArgument, order.Kind);
        Assert.Equal(("code", "bcbSgs.R1"), (code.Field, code.Rule));
        Assert.Equal("bcbSgs.R2", start.Rule);
        Assert.Equal(("startDate", "bcbSgs.R2"), (order.Field, order.Rule));
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task ARedirectIsAReplyAndIsNotFollowed()
    {
        using var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        {
            int port = ((IPEndPoint)listener.LocalEndpoint).Port;
            Task<int> server = Task.Run(async () =>
            {
                using TcpClient peer = await listener.AcceptTcpClientAsync().ConfigureAwait(true);
                using NetworkStream stream = peer.GetStream();
                var buffer = new byte[4096];
                _ = await stream.ReadAsync(buffer).ConfigureAwait(true);
                byte[] reply = Encoding.ASCII.GetBytes("HTTP/1.1 302 Found\r\nLocation: http://127.0.0.1:9/elsewhere\r\nContent-Length: 0\r\nConnection: close\r\n\r\n");
                await stream.WriteAsync(reply).ConfigureAwait(true);
                return 1;
            });
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListRegionsAsync(At($"http://127.0.0.1:{port}/")));
            Assert.Equal(ApiErrorKind.Upstream, error.Kind);
            Assert.Equal(1, await server.ConfigureAwait(true));
        }
    }

    [Fact]
    public async Task TheRequestAsksForJson()
    {
        using var script = new Script(Script.Reply(200, "[]"));
        await Ibge.ListRegionsAsync(null, script.Http);
        Assert.Equal("application/json", script.Accepts.Single());
    }

    [Theory]
    [InlineData(200)]
    [InlineData(299)]
    public async Task AnyTwoHundredIsASuccess(int status)
    {
        using var script = new Script(Script.Reply(status, "[]"));
        Assert.Empty(await Ibge.ListRegionsAsync(null, script.Http));
        Assert.Single(script.Uris);
    }

    [Fact]
    public async Task A300IsAnUpstreamErrorAtOnce()
    {
        using var script = new Script(Script.Reply(300, "[]"));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListRegionsAsync(null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
        Assert.Single(script.Uris);
    }

    [Fact]
    public async Task TheRetriesWaitOneSecondThenTwo()
    {
        using var script = new Script(Script.Reply(503, ""), Script.Reply(503, ""), Script.Reply(200, "[]"));
        var clock = Stopwatch.StartNew();
        Assert.Empty(await Ibge.ListRegionsAsync(null, script.Http));
        Assert.True(clock.Elapsed >= TimeSpan.FromSeconds(2.9), $"waited {clock.Elapsed}");
        Assert.Equal(3, script.Uris.Count);
    }

    [Fact]
    public async Task TheCallersCancellationIsNotATimeout()
    {
        using var cancel = new CancellationTokenSource();
        using var script = new Script(
            Script.Fail(new HttpRequestException("refused")),
            Script.Fail(new HttpRequestException("refused")),
            async (_, token) =>
            {
                await cancel.CancelAsync().ConfigureAwait(true);
                throw new OperationCanceledException(token);
            });
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => Ibge.ListRegionsAsync(null, script.Http, cancel.Token));
        Assert.Equal(3, script.Uris.Count);
    }

    [Fact]
    public void EveryMonthNameIsReadInAnHttpDate()
    {
        for (int month = 1; month <= 12; month++)
        {
            string text = new DateTime(1994, month, 6, 8, 49, 37).ToString("ddd, dd MMM yyyy HH:mm:ss 'GMT'", CultureInfo.InvariantCulture);
            Assert.Equal(TimeSpan.Zero, Http.RetryAfterOf(text));
        }
    }

    [Fact]
    public void ATwoDigitYearFiftyYearsAheadIsStillAhead()
    {
        // Fifty years on is the last year the two-digit rule reads as ahead. One more reads as fifty years back (C-NET-3).
        string fiftyYearsOn = DateTime.UtcNow.AddYears(50).ToString("dddd, dd-MMM-yy HH:mm:ss 'GMT'", CultureInfo.InvariantCulture);
        TimeSpan? wait = Http.RetryAfterOf(fiftyYearsOn);
        Assert.True(wait is { } span && span > TimeSpan.FromDays(49 * 365), $"wait was {wait}");
    }
}
