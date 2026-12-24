using System.Globalization;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace BrasilInterface.Apis;

/// <summary>Where and how one call sends its requests. Fn is the spec id its errors carry.</summary>
internal sealed record Client(string Fn, string BaseUrl, TimeSpan Timeout, string UserAgent);

/// <summary>A 2xx or 404 reply, or any other reply that is not an error yet (502 is retried).</summary>
internal sealed record Reply(int Status, string Text);

/// <summary>GET with the C-NET-3 rules: at most two retries, after 1 s and 2 s; redirects are never followed.</summary>
internal static class Http
{
    internal const string Version = "0.1.0";
    private static readonly TimeSpan[] Waits = [TimeSpan.FromSeconds(1), TimeSpan.FromSeconds(2)];
    private static readonly int[] RetryStatus = [502, 503, 504];
    private static readonly TimeSpan LongestTimer = TimeSpan.FromMilliseconds(int.MaxValue);
    private const long MaxWait = int.MaxValue;

    /// <summary>The body of a 2xx or 404 reply is read up to this many bytes (DEC-340).</summary>
    internal const int MaxBody = 32 * 1024 * 1024;

    // Strict: a byte that is not UTF-8 throws, so it is upstream and not a replacement character (DEC-341).
    private static readonly UTF8Encoding StrictUtf8 = new(encoderShouldEmitUTF8Identifier: false, throwOnInvalidBytes: true);

    // Printable ASCII and not only spaces: .NET sends a line break as it is, which starts another header (C-NET-2).
    private static readonly Regex AgentForm = new(@"\A *[!-~][ -~]*\z", RegexOptions.CultureInvariant);
    private static readonly Regex UrlForm = new(@"\A[!-~]+\z", RegexOptions.CultureInvariant);
    private static readonly Regex SecondsForm = new(@"\A[0-9]+\z", RegexOptions.CultureInvariant);

    // An absolute http or https URL as written: no user info, backslash, query or fragment (DEC-348, DEC-350). The port has no leading zero.
    private static readonly Regex BaseUrlForm = new(@"\A(?i:https?)://(\[[0-9A-Fa-f:.]+\]|[^/?#:@%\[\]\\]+)(:[1-9][0-9]{0,4})?(/[^?#\\]*)?\z", RegexOptions.CultureInvariant);
    private static readonly Regex DotSegmentForm = new(@"/(?:\.|%2[eE]){1,2}(?=/|\z)", RegexOptions.CultureInvariant);

    // The three forms of an HTTP date (RFC 9110, section 5.6.7). Names are read as English text, never by culture.
    private static readonly Regex[] DateForms =
    [
        new(@"\A(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun), (?<day>[0-9]{2}) (?<month>[A-Z][a-z]{2}) (?<year>[0-9]{4}) (?<time>[0-9]{2}:[0-9]{2}:[0-9]{2}) GMT\z", RegexOptions.CultureInvariant),
        new(@"\A(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday), (?<day>[0-9]{2})-(?<month>[A-Z][a-z]{2})-(?<year>[0-9]{2}) (?<time>[0-9]{2}:[0-9]{2}:[0-9]{2}) GMT\z", RegexOptions.CultureInvariant),
        new(@"\A(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) (?<month>[A-Z][a-z]{2}) (?<day>[ 0-9][0-9]) (?<time>[0-9]{2}:[0-9]{2}:[0-9]{2}) (?<year>[0-9]{4})\z", RegexOptions.CultureInvariant),
    ];
    private static readonly string[] Months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

    /// <summary>The shared transport. Its own deadline is off: each request sets its own (C-NET-2). Tests replace it to see the default hosts without a live call.</summary>
    internal static HttpClient Shared { get; set; } = new(new OneTryHandler())
    {
        Timeout = System.Threading.Timeout.InfiniteTimeSpan,
    };

    /// <summary>The client for a call, or invalid_argument for a bad timeout, baseUrl or userAgent, before any request (C-NET-2).</summary>
    internal static Client ClientOf(string fn, string defaultRoot, ClientOptions? options)
    {
        ClientOptions given = options ?? new ClientOptions();
        if (given.Timeout <= TimeSpan.Zero)
        {
            throw BrasilInterfaceApiException.BadArgument(fn, "timeout", "C-NET-2", "timeout must be above 0");
        }

        // OriginalString, not Query: a bare ? or # leaves no query or fragment to read, and the path would be swallowed.
        Uri? baseUrl = given.BaseUrl;
        if (baseUrl is not null && (!baseUrl.IsAbsoluteUri || baseUrl.Scheme is not ("http" or "https") || baseUrl.Host.Length == 0 || baseUrl.Port == 0 || !UrlForm.IsMatch(baseUrl.OriginalString) || !BaseUrlForm.IsMatch(baseUrl.OriginalString) || DotSegmentForm.IsMatch(baseUrl.OriginalString)))
        {
            throw BrasilInterfaceApiException.BadArgument(fn, "baseUrl", "C-NET-2", "baseUrl must be an absolute http or https URL with a host and no user info, ?, #, backslash or dot segment");
        }

        string agent = given.UserAgent ?? $"brasil-interface/{Version}";
        if (!AgentForm.IsMatch(agent))
        {
            throw BrasilInterfaceApiException.BadArgument(fn, "userAgent", "C-NET-2", "userAgent must be printable ASCII");
        }

        string root = baseUrl?.AbsoluteUri ?? defaultRoot;
        return new Client(fn, root.EndsWith('/') ? root[..^1] : root, given.Timeout, agent);
    }

    /// <summary>Seconds or an HTTP date give the wait in whole seconds, 0 for a date in the past; text in neither form, or a wait over 2147483647 seconds, gives null (C-NET-3, DEC-343).</summary>
    internal static TimeSpan? RetryAfterOf(string header) => RetryAfterOf(header, DateTimeOffset.UtcNow);

    /// <summary>As RetryAfterOf(string), with a date counted from now (the tests fix it).</summary>
    internal static TimeSpan? RetryAfterOf(string header, DateTimeOffset now)
    {
        string text = header.Trim(' ', '\t');
        if (SecondsForm.IsMatch(text))
        {
            return long.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out long seconds) && seconds <= MaxWait ? TimeSpan.FromSeconds(seconds) : null;
        }

        if (HttpDateOf(text) is not { } when)
        {
            return null;
        }

        // A wait is rounded up to a whole second (C-NET-3): 29.3 s gives 30.
        long wait = (long)Math.Ceiling((when - now).TotalSeconds);
        return wait < 0 ? TimeSpan.Zero : wait > MaxWait ? null : TimeSpan.FromSeconds(wait);
    }

    /// <summary>The instant of an HTTP date in one of its three forms, or null for other text or a date that does not exist.</summary>
    private static DateTimeOffset? HttpDateOf(string text)
    {
        Match? match = DateForms.Select(form => form.Match(text)).FirstOrDefault(found => found.Success);
        if (match is null)
        {
            return null;
        }

        int year = int.Parse(match.Groups["year"].Value, CultureInfo.InvariantCulture);
        if (match.Groups["year"].Length == 2)
        {
            year = FullYear(year);
        }

        string[] clock = match.Groups["time"].Value.Split(':');
        try
        {
            // A month of 0 (an unknown name) or a day or hour out of range throws: the date gives none.
            return new DateTimeOffset(
                year,
                Array.IndexOf(Months, match.Groups["month"].Value) + 1,
                int.Parse(match.Groups["day"].Value, CultureInfo.InvariantCulture),
                int.Parse(clock[0], CultureInfo.InvariantCulture),
                int.Parse(clock[1], CultureInfo.InvariantCulture),
                int.Parse(clock[2], CultureInfo.InvariantCulture),
                TimeSpan.Zero);
        }
        catch (ArgumentOutOfRangeException)
        {
            return null;
        }
    }

    /// <summary>A two-digit year is in this century, or in the last one when that would be over 50 years ahead (C-NET-3). DateTime.Year is always Gregorian.</summary>
    private static int FullYear(int year)
    {
        int now = DateTime.UtcNow.Year;
        int near = now - now % 100 + year;
        return near > now + 50 ? near - 100 : near;
    }

    /// <summary>Whether the body of a reply with this status is read: a 2xx, and a 404 that can carry the reason (DEC-340).</summary>
    internal static bool ReadsBody(int status) => status is (>= 200 and < 300) or 404;

    /// <summary>The text of a read body: at most 32 MiB and valid UTF-8, else upstream (DEC-340, DEC-341). A byte order mark is kept: it is not JSON.</summary>
    private static string TextOf(string fn, byte[] body)
    {
        if (body.Length > MaxBody)
        {
            throw new BrasilInterfaceApiException(ApiErrorKind.Upstream, fn, "C-ERR-2", $"{fn}: reply body is over 32 MiB");
        }

        try
        {
            return StrictUtf8.GetString(body);
        }
        catch (DecoderFallbackException e)
        {
            throw new BrasilInterfaceApiException(ApiErrorKind.Upstream, fn, "C-ERR-2", $"{fn}: reply body is not UTF-8", inner: e);
        }
    }

    /// <summary>The body, read only up to one chunk past the limit, so an over-size body is never held whole (DEC-340).</summary>
    private static async Task<byte[]> ReadCappedAsync(HttpContent content, CancellationToken cancellationToken)
    {
        using Stream stream = await content.ReadAsStreamAsync(cancellationToken).ConfigureAwait(false);
        using var buffer = new MemoryStream();
        byte[] chunk = new byte[81_920];
        while (buffer.Length <= MaxBody)
        {
            int read = await stream.ReadAsync(chunk, cancellationToken).ConfigureAwait(false);
            if (read == 0)
            {
                break;
            }

            await buffer.WriteAsync(chunk.AsMemory(0, read), cancellationToken).ConfigureAwait(false);
        }

        return buffer.ToArray();
    }

    /// <summary>One request, with no retry. A 429 raises here; any other status comes back.</summary>
    private static async Task<Reply> SendAsync(HttpClient http, Client client, string path, CancellationToken cancellationToken)
    {
        TimeSpan deadline = client.Timeout < LongestTimer ? client.Timeout : LongestTimer;
        using var cancel = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        cancel.CancelAfter(deadline);
        try
        {
            using var request = new HttpRequestMessage(HttpMethod.Get, client.BaseUrl + path);
            request.Headers.TryAddWithoutValidation("Accept", "application/json");
            request.Headers.TryAddWithoutValidation("User-Agent", client.UserAgent);
            using HttpResponseMessage response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, cancel.Token).ConfigureAwait(false);
            if (response.StatusCode == System.Net.HttpStatusCode.TooManyRequests)
            {
                // NonValidated gives the header as the server sent it; the typed RetryAfter would reformat some forms.
                // One Retry-After header is read; two or more give no wait (DEC-343).
                string[] headers = response.Headers.NonValidated.TryGetValues("Retry-After", out var values) ? [.. values] : [];
                string header = headers.Length == 1 ? headers[0] : "";
                throw new BrasilInterfaceApiException(ApiErrorKind.RateLimited, client.Fn, "C-ERR-2", $"{client.Fn}: HTTP 429", RetryAfterOf(header));
            }

            int status = (int)response.StatusCode;
            if (!ReadsBody(status))
            {
                return new Reply(status, "");
            }

            byte[] body = await ReadCappedAsync(response.Content, cancel.Token).ConfigureAwait(false);
            return new Reply(status, TextOf(client.Fn, body));
        }
        catch (Exception e) when (e is HttpRequestException or IOException or OperationCanceledException)
        {
            // The caller's own cancellation is not a timeout: it surfaces as OperationCanceledException.
            cancellationToken.ThrowIfCancellationRequested();
            ApiErrorKind kind = cancel.IsCancellationRequested ? ApiErrorKind.Timeout : ApiErrorKind.Network;
            throw new BrasilInterfaceApiException(kind, client.Fn, "C-ERR-2", $"{client.Fn}: {kind}", inner: e);
        }
    }

    /// <summary>GET with the retries. Gives a 2xx or 404 reply, and raises for anything else.</summary>
    internal static async Task<Reply> GetAsync(HttpClient http, Client client, string path, CancellationToken cancellationToken, Refusal? refusal = null)
    {
        for (int attempt = 0; ; attempt++)
        {
            BrasilInterfaceApiException failure;
            try
            {
                Reply reply = await SendAsync(http, client, path, cancellationToken).ConfigureAwait(false);
                if ((reply.Status is >= 200 and < 300) || reply.Status == 404)
                {
                    return reply;
                }

                failure = reply.Status == 400 && refusal is not null
                    ? new BrasilInterfaceApiException(ApiErrorKind.InvalidInput, client.Fn, refusal.Rule, $"{client.Fn}: refused by the service", field: refusal.Field)
                    : new BrasilInterfaceApiException(ApiErrorKind.Upstream, client.Fn, "C-ERR-2", $"{client.Fn}: HTTP {reply.Status}");
                if (!RetryStatus.Contains(reply.Status))
                {
                    throw failure;
                }
            }
            catch (BrasilInterfaceApiException e) when (e.Kind is ApiErrorKind.Network or ApiErrorKind.Timeout)
            {
                failure = e;
            }

            if (attempt == Waits.Length)
            {
                throw failure;
            }

            await Task.Delay(Waits[attempt], cancellationToken).ConfigureAwait(false);
        }
    }

    /// <summary>The JSON of a reply body, or null when it is not JSON. No reply shape accepts null.</summary>
    internal static JsonElement? JsonOf(string text)
    {
        try
        {
            using JsonDocument document = JsonDocument.Parse(text);
            return document.RootElement.Clone();
        }
        catch (JsonException)
        {
            return null;
        }
    }

    /// <summary>The JSON of a 2xx reply. A 404 raises not_found.</summary>
    internal static async Task<JsonElement?> GetJsonAsync(HttpClient http, Client client, string path, CancellationToken cancellationToken, Refusal? refusal = null, string notFoundRule = "C-ERR-2")
    {
        Reply reply = await GetAsync(http, client, path, cancellationToken, refusal).ConfigureAwait(false);
        if (reply.Status == 404)
        {
            throw new BrasilInterfaceApiException(ApiErrorKind.NotFound, client.Fn, notFoundRule, $"{client.Fn}: HTTP 404");
        }

        return JsonOf(reply.Text);
    }

    /// <summary>The record of a 2xx reply, or null for a 404 reply (C-NULL-1). Any other status raises.</summary>
    internal static async Task<T?> RecordOr404Async<T>(HttpClient http, Client client, string path, Func<Item, T> read, CancellationToken cancellationToken, Refusal? refusal = null)
        where T : class
    {
        Reply reply = await GetAsync(http, client, path, cancellationToken, refusal).ConfigureAwait(false);
        return reply.Status == 404 ? null : read(new Item(client.Fn, JsonOf(reply.Text)));
    }
}

/// <summary>A 400 the service sends for the value the caller gave: invalid_input naming the field and the rule (brasilApi.R2).</summary>
internal sealed record Refusal(string Field, string Rule);
