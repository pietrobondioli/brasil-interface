using System.Net;
using System.Net.Sockets;

namespace BrasilInterface.Apis;

/// <summary>
/// One try is one connection. Each request gets its own handler and socket, and a second connect in the same try throws,
/// so .NET cannot resend the request on its own when a server closes it without a reply (C-NET-3: at most 3 sends per call).
/// The reply body is read here, before the handler is disposed.
/// </summary>
internal sealed class OneTryHandler : DelegatingHandler
{
    protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellation)
    {
        var once = new OneConnection();
        using var transport = new SocketsHttpHandler { AllowAutoRedirect = false, ConnectCallback = (context, token) => once.ConnectAsync(context.DnsEndPoint, token) };
        using var invoker = new HttpMessageInvoker(transport);
        HttpResponseMessage response = await invoker.SendAsync(request, cancellation).ConfigureAwait(false);
        byte[] body = await response.Content.ReadAsByteArrayAsync(cancellation).ConfigureAwait(false);
        response.Content = new ByteArrayContent(body);
        return response;
    }
}

/// <summary>The connections of one try: the first connect works, any other raises.</summary>
internal sealed class OneConnection
{
    private int _connects;

    internal async ValueTask<Stream> ConnectAsync(DnsEndPoint endpoint, CancellationToken token)
    {
        if (Interlocked.Increment(ref _connects) > 1)
        {
            throw new IOException("a second connection in one try");
        }

        Socket socket = await OpenAsync(endpoint, token).ConfigureAwait(false);
        return new NetworkStream(socket, ownsSocket: true);
    }

    private static async ValueTask<Socket> OpenAsync(DnsEndPoint endpoint, CancellationToken token)
    {
        var socket = new Socket(SocketType.Stream, ProtocolType.Tcp);
        try
        {
            socket.NoDelay = true;
            await socket.ConnectAsync(endpoint, token).ConfigureAwait(false);
            return socket;
        }
        catch
        {
            socket.Dispose();
            throw;
        }
    }
}
