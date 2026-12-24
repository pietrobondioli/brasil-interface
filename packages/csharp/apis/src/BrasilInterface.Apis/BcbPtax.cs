using System.Globalization;
using System.Net.Http;
using System.Text.Json;

namespace BrasilInterface.Apis;

/// <summary>The closing PTAX rate of one currency on one day: the ISO date asked for, the currency code, and the buy and sell rates as decimal text.</summary>
public sealed record PtaxRate(string Date, string Currency, string Buy, string Sell);

/// <summary>The BCB PTAX closing rate of a currency on a day, from the Olinda service (bcbPtax.R1 to R8).</summary>
public static class BcbPtax
{
    private const string Fn = "bcbPtax.getRate";
    private const string DefaultRoot = "https://olinda.bcb.gov.br";
    private const string Closing = "Fechamento PTAX"; // bcbPtax.R4: the closing bulletin

    /// <summary>The closing PTAX rate of currency on date, or null when there is none, with the default options.</summary>
    public static Task<PtaxRate?> GetRateAsync(string? currency, string? date) =>
        GetRateAsync(currency, date, null);

    /// <summary>The closing PTAX rate of currency on date, or null when there is none.</summary>
    public static Task<PtaxRate?> GetRateAsync(string? currency, string? date, ClientOptions? options) =>
        GetRateAsync(currency, date, options, Http.Shared);

    /// <summary>The closing PTAX rate of currency on date, with the default options, until the token is cancelled.</summary>
    public static Task<PtaxRate?> GetRateAsync(string? currency, string? date, CancellationToken cancellationToken = default) =>
        GetRateAsync(currency, date, null, cancellationToken);

    /// <summary>The closing PTAX rate of currency on date, until the token is cancelled.</summary>
    public static Task<PtaxRate?> GetRateAsync(string? currency, string? date, ClientOptions? options, CancellationToken cancellationToken = default) =>
        GetRateAsync(currency, date, options, Http.Shared, cancellationToken);

    internal static async Task<PtaxRate?> GetRateAsync(
        string? currency,
        string? date,
        ClientOptions? options,
        HttpClient http,
        CancellationToken cancellationToken = default)
    {
        Client client = Http.ClientOf(Fn, DefaultRoot, options);
        string code = CurrencyOf(currency);
        int day = IsoDate.ParseDay(date) ?? throw BrasilInterfaceApiException.BadInput(Fn, "date", "bcbPtax.R2", "date is not an ISO date");
        string monthFirst = DateOnly.FromDayNumber(day).ToString("MM-dd-yyyy", CultureInfo.InvariantCulture);
        string path = "/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)"
            + $"?@moeda='{code}'&@dataCotacao='{monthFirst}'&$format=json";
        JsonElement? body = await Http.GetJsonAsync(http, client, path, cancellationToken, notFoundRule: "bcbPtax.R6").ConfigureAwait(false);
        Item? row = ClosingOf(client.Fn, body);
        return row is null
            ? null
            : new PtaxRate(
                DateOnly.FromDayNumber(day).ToString("yyyy-MM-dd", CultureInfo.InvariantCulture),
                code,
                row.DecimalText("cotacaoCompra"),
                row.DecimalText("cotacaoVenda"));
    }

    /// <summary>The currency code (bcbPtax.R1): text of at most 256 code points, trimmed, and three ASCII letters, in upper case.</summary>
    private static string CurrencyOf(string? value)
    {
        if (!Text.WithinCap(value))
        {
            throw BrasilInterfaceApiException.BadArgument(Fn, "currency", "bcbPtax.R1", "currency is over 256 code points");
        }

        if (value is null || !Text.WellFormed(value))
        {
            throw BrasilInterfaceApiException.BadInput(Fn, "currency", "bcbPtax.R1", "currency is not valid text");
        }

        string code = Text.Trimmed(value);
        if (code.Length != 3 || !code.All(char.IsAsciiLetter))
        {
            throw BrasilInterfaceApiException.BadArgument(Fn, "currency", "bcbPtax.R1", "currency is not three ASCII letters");
        }

        return code.ToUpperInvariant();
    }

    /// <summary>The latest closing bulletin of a reply (bcbPtax.R4), or null when there is none (R5). Every row's bulletin and time are read.</summary>
    private static Item? ClosingOf(string fn, JsonElement? body)
    {
        Item? best = null;
        string bestTime = "";
        foreach (Item row in new Item(fn, body).Items("value"))
        {
            string bulletin = row.Text("tipoBoletim");
            string time = row.Text("dataHoraCotacao");
            if (bulletin == Closing && (best is null || string.CompareOrdinal(time, bestTime) > 0))
            {
                best = row;
                bestTime = time;
            }
        }

        return best;
    }
}
