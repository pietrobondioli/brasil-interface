using System.Diagnostics;
using System.Globalization;
using System.Net;
using System.Net.Sockets;
using System.Text;
using Xunit;

namespace BrasilInterface.Apis.Tests;

/// <summary>The shared network rules (DEC-340 to DEC-350) and the identifier rules (DEC-342, DEC-345).</summary>
public class NetworkTests
{
    private const int Limit = 10 * 1024 * 1024;

    private static Func<HttpRequestMessage, CancellationToken, Task<HttpResponseMessage>> Bytes(int status, byte[] body) =>
        (_, _) => Task.FromResult(new HttpResponseMessage((HttpStatusCode)status) { Content = new ByteArrayContent(body) });

    // A JSON list of the given size in bytes: a size past the limit is still valid JSON, so only the limit can refuse it.
    private static byte[] JsonList(int size) => Encoding.ASCII.GetBytes("[" + new string(' ', size - 2) + "]");

    // A state whose name holds a byte that is not UTF-8.
    private static byte[] StateNotUtf8() =>
        [.. Encoding.ASCII.GetBytes("[{\"id\":35,\"sigla\":\"SP\",\"nome\":\"S"), 0xFF, .. Encoding.ASCII.GetBytes("o Paulo\",\"regiao\":{\"id\":3,\"sigla\":\"SE\",\"nome\":\"Sudeste\"}}]")];

    [Fact]
    public async Task A2xxBodyOverTheLimitIsUpstreamWithoutRetry()
    {
        using var script = new Script(Bytes(200, JsonList(Limit + 1)));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListRegionsAsync(null, script.Http));
        Assert.Equal((ApiErrorKind.Upstream, "C-ERR-2"), (error.Kind, error.Rule));
        Assert.Single(script.Uris);
    }

    [Fact]
    public async Task A2xxBodyOfExactlyTheLimitIsRead()
    {
        using var script = new Script(Bytes(200, JsonList(Limit)));
        Assert.Empty(await Ibge.ListRegionsAsync(null, script.Http));
    }

    [Fact]
    public async Task A404BodyOverTheLimitIsUpstreamNotNotFound()
    {
        using var script = new Script(Bytes(404, JsonList(Limit + 1)));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListRegionsAsync(null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
        Assert.Single(script.Uris);
    }

    [Theory]
    [InlineData(200)]
    [InlineData(404)]
    public async Task ABodyThatIsNotUtf8IsUpstreamWithoutRetry(int status)
    {
        using var script = new Script(Bytes(status, StateNotUtf8()));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListStatesAsync(null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
        Assert.Single(script.Uris);
    }

    [Fact]
    public async Task AByteOrderMarkIsNotPartOfTheText()
    {
        byte[] body = [0xEF, 0xBB, 0xBF, .. Encoding.UTF8.GetBytes("[]")];
        using var script = new Script(Bytes(200, body));
        Assert.Empty(await Ibge.ListRegionsAsync(null, script.Http));
    }

    [Fact]
    public async Task AnErrorStatusDoesNotReadItsBody()
    {
        using var script = new Script((_, _) => Task.FromResult(new HttpResponseMessage(HttpStatusCode.InternalServerError) { Content = new UnreadableContent() }));
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListRegionsAsync(null, script.Http));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
        Assert.Single(script.Uris);
    }

    [Theory]
    [InlineData(200)]
    [InlineData(500)]
    public async Task ABodyOverTheLimitOnARealSocketIsUpstreamWithNoRetry(int status)
    {
        byte[] body = JsonList(Limit + 1);
        using var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        int connections = 0;
        Task server = Task.Run(async () =>
        {
            try
            {
                while (true)
                {
                    using TcpClient peer = await listener.AcceptTcpClientAsync().ConfigureAwait(false);
                    Interlocked.Increment(ref connections);
                    NetworkStream stream = peer.GetStream();
                    _ = await stream.ReadAsync(new byte[4096]).ConfigureAwait(false);
                    byte[] head = Encoding.ASCII.GetBytes($"HTTP/1.1 {status} X\r\nContent-Length: {body.Length}\r\nConnection: close\r\n\r\n");
                    await stream.WriteAsync(head).ConfigureAwait(false);
                    try
                    {
                        await stream.WriteAsync(body).ConfigureAwait(false);
                    }
                    catch (IOException)
                    {
                        // The client stopped reading at the limit and closed the socket.
                    }
                }
            }
            catch (Exception e) when (e is ObjectDisposedException or InvalidOperationException or SocketException or IOException)
            {
                // The listener is stopped when the test ends.
            }
        });

        var clock = Stopwatch.StartNew();
        var options = new ClientOptions { BaseUrl = new Uri($"http://127.0.0.1:{Port(listener)}/") };
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.ListRegionsAsync(options));
        Assert.Equal(ApiErrorKind.Upstream, error.Kind);
        Assert.True(clock.Elapsed < TimeSpan.FromSeconds(2), $"took {clock.Elapsed}");
        Assert.Equal(1, Volatile.Read(ref connections));
        listener.Stop();
        await server.ConfigureAwait(true);
    }

    [Fact]
    public void ADelayInSecondsUpToTheCapIsTheWaitAndOverItIsNoWait()
    {
        Assert.Equal(TimeSpan.FromSeconds(2_147_483_647), Http.RetryAfterOf("2147483647"));
        Assert.Null(Http.RetryAfterOf("2147483648"));
        Assert.Null(Http.RetryAfterOf("99999999999999999999"));
    }

    [Fact]
    public void AnHttpDateBeyondTheCapIsNoWait()
    {
        Assert.Null(Http.RetryAfterOf("Fri, 31 Dec 9999 23:59:59 GMT"));
    }

    [Theory]
    [InlineData("Wed, 29 Feb 2015 07:28:00 GMT")]
    [InlineData("Sun, 06 Nov 1994 08:49:60 GMT")]
    [InlineData("Sun, 06 Nov 1994 24:00:00 GMT")]
    [InlineData("Sun, 06 Nov 1994 08:60:00 GMT")]
    public void AnImpossibleHttpDateIsNoWait(string header)
    {
        Assert.Null(Http.RetryAfterOf(header));
    }

    [Fact]
    public void TheWaitOfAnHttpDateIsWholeSeconds()
    {
        string tenMinutesOn = DateTimeOffset.UtcNow.AddMinutes(10).ToString("ddd, dd MMM yyyy HH:mm:ss 'GMT'", CultureInfo.InvariantCulture);
        TimeSpan? wait = Http.RetryAfterOf(tenMinutesOn);
        Assert.True(wait is { } span && span.Ticks % TimeSpan.TicksPerSecond == 0 && span >= TimeSpan.FromSeconds(598), $"wait was {wait}");
    }

    [Fact]
    public async Task ARefusedUrlCharIsPercentEncodedInTheRequest()
    {
        using var script = new Script(Script.Reply(200, "[]"));
        var options = new ClientOptions { BaseUrl = new Uri("https://h.test/a{b|c%zz") };
        Assert.Empty(await Ibge.ListRegionsAsync(options, script.Http));
        Assert.StartsWith("https://h.test/a%7Bb%7Cc%25zz/api/", script.Uris[0], StringComparison.Ordinal);
    }

    [Fact]
    public async Task AnUnderscoreHostAndAnIpv6LiteralAreAccepted()
    {
        using var script = new Script(Script.Reply(200, "[]"), Script.Reply(200, "[]"));
        Assert.Empty(await Ibge.ListRegionsAsync(new ClientOptions { BaseUrl = new Uri("http://my_host.test:8080/") }, script.Http));
        Assert.Empty(await Ibge.ListRegionsAsync(new ClientOptions { BaseUrl = new Uri("http://[::1]:8080/") }, script.Http));
        Assert.Equal("http://my_host.test:8080/api/v1/localidades/regioes", script.Uris[0]);
        Assert.StartsWith("http://[::1]:8080/api/", script.Uris[1], StringComparison.Ordinal);
    }

    [Fact]
    public async Task TheSchemeIsAsciiLettersInAnyCaseAndNotFolded()
    {
        using var script = new Script(Script.Reply(200, "[]"));
        Assert.Empty(await Ibge.ListRegionsAsync(new ClientOptions { BaseUrl = new Uri("HtTpS://h.test/") }, script.Http));
        Assert.StartsWith("https://h.test/", script.Uris[0], StringComparison.Ordinal);

        // U+017F (long s) is not an s: the platform does not fold it, so it is no https scheme.
        Uri.TryCreate("htt\u017Fs://h.test/", UriKind.Absolute, out Uri? folded);
        Assert.NotEqual("https", folded?.Scheme);
    }

    [Fact]
    public async Task ANullCodeIsInvalidInputBeforeAnyRequest()
    {
        using var script = new Script();
        BrasilInterfaceApiException error = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.GetMunicipalityAsync(null, null, script.Http));
        Assert.Equal((ApiErrorKind.InvalidInput, "code", "C-NORM-1"), (error.Kind, error.Field, error.Rule));
        Assert.Empty(script.Uris);
    }

    [Fact]
    public async Task ACodeOfMoreThan256CodePointsOrNotTextIsInvalidInputBeforeAnyRequest()
    {
        using var script = new Script();
        BrasilInterfaceApiException overCap = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.GetCnaeAsync(new string('1', 256) + "\ud800", null, script.Http));
        Assert.Equal((ApiErrorKind.InvalidInput, "C-NORM-8"), (overCap.Kind, overCap.Rule));

        BrasilInterfaceApiException notText = await Assert.ThrowsAsync<BrasilInterfaceApiException>(() => Ibge.GetCnaeAsync(new string('1', 255) + "\ud800", null, script.Http));
        Assert.Equal((ApiErrorKind.InvalidInput, "C-NORM-1"), (notText.Kind, notText.Rule));
        Assert.Empty(script.Uris);
    }

    private static int Port(TcpListener listener) => ((IPEndPoint)listener.LocalEndpoint).Port;

    /// <summary>A body that fails when it is read: a status whose body is not read must not touch it.</summary>
    private sealed class UnreadableContent : HttpContent
    {
        protected override Task SerializeToStreamAsync(Stream stream, TransportContext? context) => throw new InvalidOperationException("the body was read");

        protected override bool TryComputeLength(out long length)
        {
            length = 0;
            return false;
        }
    }
}
