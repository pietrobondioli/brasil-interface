using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.Json.Nodes;
using BrasilInterface.Apis.Eval;
using Xunit;

namespace BrasilInterface.Apis.Tests;

/// <summary>Transport edges on real loopback sockets, and the standard error constructors.</summary>
public class EdgeTests
{
    [Fact]
    public void TheStandardErrorConstructorsAreInvalidInputWithNoFunction()
    {
        Assert.Equal(ApiErrorKind.InvalidInput, new BrasilInterfaceApiException().Kind);
        Assert.Equal("", new BrasilInterfaceApiException().Function);
        Assert.Null(new BrasilInterfaceApiException().Rule);
        Assert.Equal("", new BrasilInterfaceApiException("bad").Function);
        Assert.Equal("bad", new BrasilInterfaceApiException("bad").Message);
        var inner = new IOException("cause");
        BrasilInterfaceApiException wrapped = new("bad", inner);
        Assert.Same(inner, wrapped.InnerException);
        Assert.Equal(ApiErrorKind.InvalidInput, wrapped.Kind);
        Assert.Equal("", wrapped.Function);
    }

    [Fact]
    public async Task OneConnectionOpensOneSocketPerTry()
    {
        using var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        var endpoint = new DnsEndPoint("127.0.0.1", Port(listener));
        var once = new OneConnection();
        Stream first = await once.ConnectAsync(endpoint, CancellationToken.None).ConfigureAwait(true);
        await first.DisposeAsync().ConfigureAwait(true);

        await Assert.ThrowsAsync<IOException>(() => once.ConnectAsync(endpoint, CancellationToken.None).AsTask()).ConfigureAwait(true);
    }

    [Fact]
    public async Task AFailedConnectRaisesTheSocketError()
    {
        int port;
        using (var probe = new TcpListener(IPAddress.Loopback, 0))
        {
            probe.Start();
            port = Port(probe);
        }

        var endpoint = new DnsEndPoint("127.0.0.1", port);
        await Assert.ThrowsAsync<SocketException>(() => new OneConnection().ConnectAsync(endpoint, CancellationToken.None).AsTask()).ConfigureAwait(true);
    }

    [Fact]
    public async Task AServerThatClosesWithoutAReplyGetsExactlyThreeTries()
    {
        using var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        int accepted = 0;
        Task serve = Task.Run(async () =>
        {
            try
            {
                while (true)
                {
                    using Socket socket = await listener.AcceptSocketAsync().ConfigureAwait(true);
                    Interlocked.Increment(ref accepted);
                    await socket.ReceiveAsync(new byte[4096]).ConfigureAwait(true);
                }
            }
            catch (Exception e) when (e is ObjectDisposedException or SocketException or IOException)
            {
                // The listener is stopped after the last try.
            }
        });
        var options = new ClientOptions { BaseUrl = new Uri($"http://127.0.0.1:{Port(listener)}/") };

        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListStatesAsync(options)).ConfigureAwait(true);

        Assert.Equal(ApiErrorKind.Network, error.Kind);
        listener.Stop();
        await serve.ConfigureAwait(true);
        Assert.Equal(3, accepted);
    }

    [Fact]
    public async Task AListOfNonObjectsIsUpstream()
    {
        using var script = new Script(Script.Reply(200, "[1]"));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListStatesAsync(null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task AnIdBeyondTheSafeIntegersIsUpstream()
    {
        using var script = new Script(Script.Reply(200, """[{"id":9007199254740992,"sigla":"SP","nome":"x","regiao":{"id":3,"sigla":"SE","nome":"Sudeste"}}]"""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListStatesAsync(null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task ACnaeListWithAnEntryIsUpstream()
    {
        using var script = new Script(Script.Reply(200, """[{"id":4929902,"descricao":"x","classe":{"id":4922},"observacoes":[]}]"""));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.GetCnaeAsync("4929902", null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task ANonJsonCnaeReplyIsUpstream()
    {
        using var script = new Script(Script.Reply(200, "not json"));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.GetCnaeAsync("4929902", null, script.Http)).ConfigureAwait(true);
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
    }

    [Fact]
    public async Task AFebruaryWindowThatIsNotOnThe29thIsTenYearsOnAsItIs()
    {
        using var script = new Script(Script.Reply(200, "[]"));
        await BcbSgs.GetSeriesAsync(433, "2025-02-28", "2026-02-27", null, script.Http).ConfigureAwait(true);
        Assert.Contains("dataInicial=28/02/2025&dataFinal=27/02/2026", script.Uris[0], StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("servicodados.ibge.gov.br")]
    [InlineData("/api/v1/")]
    [InlineData("ftp://servicodados.ibge.gov.br/")]
    [InlineData("https:host")]
    public async Task ABaseUrlThatIsNotAbsoluteHttpWithAHostIsInvalidArgumentBeforeAnyRequest(string text)
    {
        var url = new Uri(text, UriKind.RelativeOrAbsolute);
        using var script = new Script();
        var options = new ClientOptions { BaseUrl = url };

        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListStatesAsync(options, script.Http)).ConfigureAwait(true);

        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AnAbsoluteHttpsUrlWithAHostIsUsedAsIs()
    {
        using var script = new Script(Script.Reply(200, "[]"));
        var options = new ClientOptions { BaseUrl = new Uri("https://example.test/root/") };
        Assert.Empty(await Ibge.ListStatesAsync(options, script.Http).ConfigureAwait(true));
        Assert.StartsWith("https://example.test/root/api/v1/localidades/estados", script.Uris[0], StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("http://servicodados.ibge.gov.br?")]
    [InlineData("http://servicodados.ibge.gov.br#")]
    [InlineData("https://example.test/root?a=1")]
    [InlineData("https://example.test/root#top")]
    public async Task ABaseUrlWithAQueryOrAFragmentIsInvalidArgumentBeforeAnyRequest(string text)
    {
        using var script = new Script();
        var options = new ClientOptions { BaseUrl = new Uri(text, UriKind.Absolute) };

        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListStatesAsync(options, script.Http)).ConfigureAwait(true);

        Assert.Equal(ApiErrorKind.InvalidArgument, error.Kind);
        Assert.Equal("baseUrl", error.Field);
        Assert.Empty(script.Uris);
    }

    [Theory]
    [InlineData("https://")]
    [InlineData("https:///host")]
    public async Task AnEvalUrlNoUriAcceptsIsInvalidArgumentForBaseUrl(string text)
    {
        string request = "{\"fn\":\"ibge.listStates\",\"args\":[],\"options\":{\"baseUrl\":\"" + text + "\"}}";
        JsonObject reply = await Program.RespondAsync(request).ConfigureAwait(true);
        JsonObject error = reply["error"]!.AsObject();
        Assert.Equal("invalid_argument", error["kind"]!.GetValue<string>());
        Assert.Equal("ibge.listStates", error["function"]!.GetValue<string>());
        Assert.Equal("baseUrl", error["field"]!.GetValue<string>());
        Assert.Equal("C-NET-2", error["rule"]!.GetValue<string>());
        Assert.False(string.IsNullOrEmpty(error["message"]!.GetValue<string>()));
    }

    [Theory]
    [InlineData("baseUrl", "1")]
    [InlineData("timeout", "\"1\"")]
    [InlineData("userAgent", "[]")]
    public async Task AnEvalOptionOfAWrongTypeIsInvalidArgument(string key, string value)
    {
        JsonObject reply = await Program.RespondAsync("{\"fn\":\"ibge.listStates\",\"options\":{\"" + key + "\":" + value + "}}").ConfigureAwait(true);
        Assert.Equal("invalid_argument", reply["error"]?["kind"]?.GetValue<string>());
        Assert.Equal(key, reply["error"]?["field"]?.GetValue<string>());
    }

    [Theory]
    [InlineData("bcbSgs.getSeries", "433,5,\"2024-01-02\"", "not representable: argument 1 is not a string in C#")]
    [InlineData("ibge.listStates", "\"x\"", "ibge.listStates takes 0 arguments, got 1")]
    public async Task ARequestCSharpCannotSendIsRefused(string fn, string args, string message)
    {
        JsonObject reply = await Program.RespondAsync("{\"fn\":\"" + fn + "\",\"args\":[" + args + "]}").ConfigureAwait(true);
        Assert.Equal(message, reply["refused"]?.GetValue<string>());
    }

    [Fact]
    public async Task ACodeThatIsNotWholeIsJudgedBeforeADateThatIsNotText()
    {
        JsonObject reply = await Program.RespondAsync("{\"fn\":\"bcbSgs.getSeries\",\"args\":[1.5,5,\"2024-01-02\"]}").ConfigureAwait(true);
        Assert.Equal("bcbSgs.R1", reply["error"]?["rule"]?.GetValue<string>());
    }

    [Fact]
    public void ARequestLineEndsAtTheNewlineOnly()
    {
        using var input = new StringReader("a\rb\r\n\nc");
        Assert.Equal(["a\rb\r", "", "c"], Program.Lines(input));
    }

    [Fact]
    public async Task ALoneSurrogateIsRefusedBeforeAnyRequest()
    {
        const string Half = "\ud800";
        using var script = new Script();
        (string? Field, ApiErrorKind Kind, Func<Task> Call)[] calls =
        [
            ("uf", ApiErrorKind.InvalidArgument, () => Ibge.ListMunicipalitiesAsync(Half, null, script.Http)),
            ("code", ApiErrorKind.InvalidArgument, () => Ibge.GetMunicipalityAsync(Half, null, script.Http)),
            ("code", ApiErrorKind.InvalidArgument, () => Ibge.GetCnaeAsync(Half, null, script.Http)),
            ("userAgent", ApiErrorKind.InvalidArgument, () => Ibge.ListStatesAsync(new ClientOptions { UserAgent = Half }, script.Http)),
            (null, ApiErrorKind.InvalidInput, () => BcbSgs.GetSeriesAsync(433, Half, "2024-01-01", null, script.Http)),
        ];
        foreach ((string? field, ApiErrorKind kind, Func<Task> call) in calls)
        {
            BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(call).ConfigureAwait(true);
            Assert.Equal((kind, field), (error.Kind, error.Field));
        }

        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AConnectionIsClosedOnceItsReplyIsRead()
    {
        using var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        Task<bool> sawClose = Task.Run(async () =>
        {
            using TcpClient peer = await listener.AcceptTcpClientAsync().ConfigureAwait(true);
            using NetworkStream stream = peer.GetStream();
            var buffer = new byte[4096];
            _ = await stream.ReadAsync(buffer).ConfigureAwait(true);
            byte[] reply = Encoding.ASCII.GetBytes("HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n[]");
            await stream.WriteAsync(reply).ConfigureAwait(true);

            // The client keeps a kept-alive socket until the call ends: its close reaches the peer as end of stream.
            using var patience = new CancellationTokenSource(TimeSpan.FromSeconds(5));
            try
            {
                return await stream.ReadAsync(buffer, patience.Token).ConfigureAwait(true) == 0;
            }
            catch (OperationCanceledException)
            {
                return false;
            }
        });

        Assert.Empty(await Ibge.ListRegionsAsync(new ClientOptions { BaseUrl = new Uri($"http://127.0.0.1:{Port(listener)}/") }));
        Assert.True(await sawClose.ConfigureAwait(true));
    }

    [Theory]
    [InlineData("ftp://h.test/")]
    [InlineData("http://h.test/?q=1")]
    [InlineData("http://h.test/#x")]
    public async Task ABaseUrlThatIsNotPlainHttpIsRefusedBeforeAnyRequest(string root)
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(
            () => Ibge.ListRegionsAsync(new ClientOptions { BaseUrl = new Uri(root) }, script.Http));
        Assert.Equal((ApiErrorKind.InvalidArgument, "baseUrl", "C-NET-2"), (error.Kind, error.Field, error.Rule));
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task AUserAgentThatIsNotPrintableAsciiIsRefused()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(
            () => Ibge.ListRegionsAsync(new ClientOptions { UserAgent = "tool\nx" }, script.Http));
        Assert.Equal((ApiErrorKind.InvalidArgument, "userAgent", "C-NET-2"), (error.Kind, error.Field, error.Rule));
        Assert.Empty(script.Uris);
    }

    private static int Port(TcpListener listener) => ((IPEndPoint)listener.LocalEndpoint).Port;
}
