using System.Globalization;
using System.Net.Http;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace BrasilInterface.Apis;

/// <summary>One point of a series: its ISO date, and its value as the API wrote it.</summary>
public sealed record SeriesPoint(string Date, string Value);

/// <summary>The BCB SGS time series (bcbSgs.R1 to R7, R11 to R13).</summary>
public static class BcbSgs
{
    private const string DefaultRoot = "https://api.bcb.gov.br";
    private const long MaxSafeInteger = 9_007_199_254_740_991; // a code is a safe integer (R1)
    private const long SelicCode = 11; // bcbSgs.R11: the daily Selic rate
    private static readonly Regex ReplyDate = new(@"\A(?<day>[0-9]{2})/(?<month>[0-9]{2})/(?<year>[0-9]{4})\z", RegexOptions.CultureInvariant);
    private static readonly Regex Decimal = new(@"\A-?[0-9]+(?:\.[0-9]+)?\z", RegexOptions.CultureInvariant);

    /// <summary>The points of a series from startDate to endDate, both included, in date order, with the default options.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> GetSeriesAsync(long code, string? startDate, string? endDate) =>
        GetSeriesAsync(code, startDate, endDate, null);

    /// <summary>The points of a series from startDate to endDate, both included, in date order.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> GetSeriesAsync(long code, string? startDate, string? endDate, ClientOptions? options) =>
        GetSeriesAsync(code, startDate, endDate, options, Http.Shared);

    /// <summary>The points of a series from startDate to endDate, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> GetSeriesAsync(
        long code, string? startDate, string? endDate, CancellationToken cancellationToken = default) =>
        GetSeriesAsync(code, startDate, endDate, null, cancellationToken);

    /// <summary>The points of a series from startDate to endDate, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> GetSeriesAsync(
        long code, string? startDate, string? endDate, ClientOptions? options, CancellationToken cancellationToken = default) =>
        GetSeriesAsync(code, startDate, endDate, options, Http.Shared, cancellationToken);

    /// <summary>The daily Selic rate (% a.d.) from startDate to endDate, both included, in date order, with the default options (R11).</summary>
    public static Task<IReadOnlyList<SeriesPoint>> SelicAsync(string? startDate, string? endDate) =>
        SelicAsync(startDate, endDate, null);

    /// <summary>The daily Selic rate (% a.d.) from startDate to endDate, both included, in date order.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> SelicAsync(string? startDate, string? endDate, ClientOptions? options) =>
        SelicAsync(startDate, endDate, options, Http.Shared);

    /// <summary>The daily Selic rate (% a.d.) from startDate to endDate, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> SelicAsync(
        string? startDate, string? endDate, CancellationToken cancellationToken = default) =>
        SelicAsync(startDate, endDate, null, cancellationToken);

    /// <summary>The daily Selic rate (% a.d.) from startDate to endDate, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> SelicAsync(
        string? startDate, string? endDate, ClientOptions? options, CancellationToken cancellationToken = default) =>
        SelicAsync(startDate, endDate, options, Http.Shared, cancellationToken);

    internal static Task<IReadOnlyList<SeriesPoint>> SelicAsync(
        string? startDate,
        string? endDate,
        ClientOptions? options,
        HttpClient http,
        CancellationToken cancellationToken = default) =>
        SeriesAsync("bcbSgs.selic", SelicCode, startDate, endDate, options, http, cancellationToken);

    /// <summary>The monthly IPCA change (% a month) from startDate to endDate, both included, in date order, with the default options (R12).</summary>
    public static Task<IReadOnlyList<SeriesPoint>> IpcaAsync(string? startDate, string? endDate) =>
        IpcaAsync(startDate, endDate, null);

    /// <summary>The monthly IPCA change (% a month) from startDate to endDate, both included, in date order.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> IpcaAsync(string? startDate, string? endDate, ClientOptions? options) =>
        IpcaAsync(startDate, endDate, options, Http.Shared);

    /// <summary>The monthly IPCA change (% a month) from startDate to endDate, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> IpcaAsync(
        string? startDate, string? endDate, CancellationToken cancellationToken = default) =>
        IpcaAsync(startDate, endDate, null, cancellationToken);

    /// <summary>The monthly IPCA change (% a month) from startDate to endDate, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> IpcaAsync(
        string? startDate, string? endDate, ClientOptions? options, CancellationToken cancellationToken = default) =>
        IpcaAsync(startDate, endDate, options, Http.Shared, cancellationToken);

    internal static Task<IReadOnlyList<SeriesPoint>> IpcaAsync(
        string? startDate,
        string? endDate,
        ClientOptions? options,
        HttpClient http,
        CancellationToken cancellationToken = default) =>
        SeriesAsync("bcbSgs.ipca", 433, startDate, endDate, options, http, cancellationToken);

    /// <summary>The daily CDI rate (% a.d.) from startDate to endDate, both included, in date order, with the default options (R13).</summary>
    public static Task<IReadOnlyList<SeriesPoint>> CdiAsync(string? startDate, string? endDate) =>
        CdiAsync(startDate, endDate, null);

    /// <summary>The daily CDI rate (% a.d.) from startDate to endDate, both included, in date order.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> CdiAsync(string? startDate, string? endDate, ClientOptions? options) =>
        CdiAsync(startDate, endDate, options, Http.Shared);

    /// <summary>The daily CDI rate (% a.d.) from startDate to endDate, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> CdiAsync(
        string? startDate, string? endDate, CancellationToken cancellationToken = default) =>
        CdiAsync(startDate, endDate, null, cancellationToken);

    /// <summary>The daily CDI rate (% a.d.) from startDate to endDate, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<SeriesPoint>> CdiAsync(
        string? startDate, string? endDate, ClientOptions? options, CancellationToken cancellationToken = default) =>
        CdiAsync(startDate, endDate, options, Http.Shared, cancellationToken);

    internal static Task<IReadOnlyList<SeriesPoint>> CdiAsync(
        string? startDate,
        string? endDate,
        ClientOptions? options,
        HttpClient http,
        CancellationToken cancellationToken = default) =>
        SeriesAsync("bcbSgs.cdi", 12, startDate, endDate, options, http, cancellationToken);

    internal static Task<IReadOnlyList<SeriesPoint>> GetSeriesAsync(
        long code,
        string? startDate,
        string? endDate,
        ClientOptions? options,
        HttpClient http,
        CancellationToken cancellationToken = default) =>
        SeriesAsync("bcbSgs.getSeries", code, startDate, endDate, options, http, cancellationToken);

    /// <summary>The points of a series, with the errors named after fn (getSeries or selic).</summary>
    private static async Task<IReadOnlyList<SeriesPoint>> SeriesAsync(
        string fn,
        long code,
        string? startDate,
        string? endDate,
        ClientOptions? options,
        HttpClient http,
        CancellationToken cancellationToken)
    {
        Client client = Http.ClientOf(fn, DefaultRoot, options);
        if (code is < 1 or > MaxSafeInteger)
        {
            throw BrasilInterfaceApiException.BadArgument(fn, "code", "bcbSgs.R1", "code must be a safe integer of 1 or more");
        }

        int start = DayOf(fn, startDate);
        int end = DayOf(fn, endDate);
        if (start > end)
        {
            throw BrasilInterfaceApiException.BadArgument(fn, "startDate", "bcbSgs.R2", "startDate is after endDate");
        }

        var points = new List<SeriesPoint>();
        foreach ((int from, int to) in Windows(start, end))
        {
            string range = $"dataInicial={IsoDate.Brazilian(from)}&dataFinal={IsoDate.Brazilian(to)}";
            string series = code.ToString(CultureInfo.InvariantCulture);
            points.AddRange(await WindowPointsAsync(http, client, $"/dados/serie/bcdata.sgs.{series}/dados?formato=json&{range}", cancellationToken).ConfigureAwait(false));
        }

        return points.OrderBy(p => p.Date, StringComparer.Ordinal).ToList();
    }

    private static int DayOf(string fn, string? value) =>
        IsoDate.ParseDay(value) ?? throw new BrasilInterfaceApiException(ApiErrorKind.InvalidInput, fn, "bcbSgs.R2", $"{fn}: not an ISO date");

    /// <summary>Consecutive windows of at most ten years, in date order (R3).</summary>
    private static IEnumerable<(int From, int To)> Windows(int start, int end)
    {
        for (int from = start; ;)
        {
            int last = IsoDate.TenYearsLater(from) - 1;
            if (last >= end)
            {
                yield return (from, end);
                yield break;
            }

            yield return (from, last);
            from = last + 1;
        }
    }

    /// <summary>The points of one window. A 404 whose erro is an object means there are none; an erro list is not that reply (R6, R7).</summary>
    private static async Task<IReadOnlyList<SeriesPoint>> WindowPointsAsync(HttpClient http, Client client, string path, CancellationToken cancellationToken)
    {
        Reply reply = await Http.GetAsync(http, client, path, cancellationToken).ConfigureAwait(false);
        JsonElement? body = Http.JsonOf(reply.Text);
        if (reply.Status == 404)
        {
            if (body is { ValueKind: JsonValueKind.Object } found
                && found.TryGetProperty("erro", out JsonElement erro)
                && erro.ValueKind == JsonValueKind.Object)
            {
                return [];
            }

            throw new BrasilInterfaceApiException(ApiErrorKind.NotFound, client.Fn, "bcbSgs.R7", $"{client.Fn}: HTTP 404");
        }

        return Item.ArrayOf(client.Fn, body).Select(item => PointOf(client.Fn, item)).ToList();
    }

    /// <summary>One object of a reply (R5): a dd/MM/yyyy date and a decimal value text.</summary>
    private static SeriesPoint PointOf(string fn, JsonElement item)
    {
        var raw = new Item(fn, item);
        Match match = ReplyDate.Match(raw.Text("data"));
        string value = raw.Text("valor");
        if (!match.Success)
        {
            throw Item.Mismatch(fn);
        }

        string date = $"{match.Groups["year"].Value}-{match.Groups["month"].Value}-{match.Groups["day"].Value}";
        if (IsoDate.ParseDay(date) is null || !Decimal.IsMatch(value))
        {
            throw Item.Mismatch(fn);
        }

        return new SeriesPoint(date, value);
    }
}
