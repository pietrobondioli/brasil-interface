using System.Net;
using System.Text;

namespace BrasilInterface.Apis.Tests;

/// <summary>A scripted transport: each request takes the next step, and the URIs and User-Agents are recorded.</summary>
internal sealed class Script : HttpMessageHandler
{
    private readonly Queue<Func<HttpRequestMessage, CancellationToken, Task<HttpResponseMessage>>> _steps;
    private readonly HttpClient _http;

    internal Script(params Func<HttpRequestMessage, CancellationToken, Task<HttpResponseMessage>>[] steps)
    {
        _steps = new(steps);
        _http = new HttpClient(this);
    }

    internal HttpClient Http => _http;

    internal List<string> Uris { get; } = [];

    internal List<string> Agents { get; } = [];

    internal List<string> Accepts { get; } = [];

    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
    {
        Uris.Add(request.RequestUri!.AbsoluteUri);
        Agents.Add(request.Headers.TryGetValues("User-Agent", out IEnumerable<string>? values) ? values.Single() : "");
        Accepts.Add(request.Headers.TryGetValues("Accept", out IEnumerable<string>? accept) ? accept.Single() : "");
        return _steps.Dequeue()(request, cancellationToken);
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            _http.Dispose();
        }

        base.Dispose(disposing);
    }

    /// <summary>A reply with a status, a body and headers.</summary>
    internal static Func<HttpRequestMessage, CancellationToken, Task<HttpResponseMessage>> Reply(int status, string body, params (string Name, string Value)[] headers) =>
        (_, _) =>
        {
            var response = new HttpResponseMessage((HttpStatusCode)status) { Content = new StringContent(body, Encoding.UTF8) };
            foreach ((string name, string value) in headers)
            {
                response.Headers.TryAddWithoutValidation(name, value);
            }

            return Task.FromResult(response);
        };

    /// <summary>A transport failure before any reply.</summary>
    internal static Func<HttpRequestMessage, CancellationToken, Task<HttpResponseMessage>> Fail(Exception error) =>
        (_, _) => Task.FromException<HttpResponseMessage>(error);

    /// <summary>A request that never gets a reply: it ends when the client cancels it.</summary>
    internal static Func<HttpRequestMessage, CancellationToken, Task<HttpResponseMessage>> Hang() =>
        async (_, cancellation) =>
        {
            await Task.Delay(Timeout.Infinite, cancellation).ConfigureAwait(true);
            return new HttpResponseMessage();
        };
}
