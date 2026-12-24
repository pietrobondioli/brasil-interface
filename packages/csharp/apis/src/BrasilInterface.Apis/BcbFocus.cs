using System.Globalization;
using System.Net.Http;
using System.Text;
using System.Text.Json;

namespace BrasilInterface.Apis;

/// <summary>
/// One annual row of a Focus survey. The decimals are texts, as the BCB writes them. Detail, Min, Max and Respondents are null
/// when the reply sends null.
/// </summary>
public sealed record Expectation(
    string Indicator,
    string? Detail,
    string SurveyDate,
    string ReferenceYear,
    string Mean,
    string Median,
    string StandardDeviation,
    string? Min,
    string? Max,
    long? Respondents,
    long BaseCount);

/// <summary>The BCB Focus annual market expectations of one indicator, from the Olinda service (bcbFocus.R1 to R8).</summary>
public static class BcbFocus
{
    private const string Fn = "bcbFocus.getExpectations";
    private const string DefaultRoot = "https://olinda.bcb.gov.br";
    private const string RowsPath = "/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais";

    /// <summary>Every annual row of one indicator, newest survey first, with the default options (R4).</summary>
    public static Task<IReadOnlyList<Expectation>> GetExpectationsAsync(string? indicator) =>
        GetExpectationsAsync(indicator, null);

    /// <summary>Every annual row of one indicator, newest survey first.</summary>
    public static Task<IReadOnlyList<Expectation>> GetExpectationsAsync(string? indicator, ClientOptions? options) =>
        GetExpectationsAsync(indicator, options, Http.Shared);

    /// <summary>Every annual row of one indicator, with the default options, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<Expectation>> GetExpectationsAsync(string? indicator, CancellationToken cancellationToken = default) =>
        GetExpectationsAsync(indicator, null, cancellationToken);

    /// <summary>Every annual row of one indicator, until the token is cancelled.</summary>
    public static Task<IReadOnlyList<Expectation>> GetExpectationsAsync(string? indicator, ClientOptions? options, CancellationToken cancellationToken = default) =>
        GetExpectationsAsync(indicator, options, Http.Shared, cancellationToken);

    internal static async Task<IReadOnlyList<Expectation>> GetExpectationsAsync(
        string? indicator,
        ClientOptions? options,
        HttpClient http,
        CancellationToken cancellationToken = default)
    {
        Client client = Http.ClientOf(Fn, DefaultRoot, options);
        string text = IndicatorOf(indicator);
        string path = $"{RowsPath}?$filter=Indicador%20eq%20%27{LiteralOf(text)}%27&$orderby=Data%20desc,DataReferencia%20desc&$format=json";
        JsonElement? body = await Http.GetJsonAsync(http, client, path, cancellationToken, notFoundRule: "bcbFocus.R6").ConfigureAwait(false);
        return new Item(Fn, body).Items("value").Select(Row).ToList();
    }

    /// <summary>The indicator after trim (bcbFocus.R1): text of at most 256 code points, and not empty.</summary>
    private static string IndicatorOf(string? value)
    {
        if (!Text.WithinCap(value))
        {
            throw BrasilInterfaceApiException.BadArgument(Fn, "indicator", "bcbFocus.R1", "indicator is over 256 code points");
        }

        if (value is null || !Text.WellFormed(value))
        {
            throw BrasilInterfaceApiException.BadInput(Fn, "indicator", "bcbFocus.R1", "indicator is not valid text");
        }

        string text = Text.Trimmed(value);
        if (text.Length == 0)
        {
            throw BrasilInterfaceApiException.BadArgument(Fn, "indicator", "bcbFocus.R1", "indicator is empty");
        }

        return text;
    }

    /// <summary>
    /// The OData string literal of the indicator (bcbFocus.R2): each quote doubled, then the UTF-8 bytes that are not unreserved
    /// characters (RFC 3986) written as %XX.
    /// </summary>
    private static string LiteralOf(string text)
    {
        var literal = new StringBuilder();
        foreach (byte b in Encoding.UTF8.GetBytes(text.Replace("'", "''", StringComparison.Ordinal)))
        {
            if (b < 0x80 && (char.IsAsciiLetterOrDigit((char)b) || b is (byte)'-' or (byte)'.' or (byte)'_' or (byte)'~'))
            {
                literal.Append((char)b);
            }
            else
            {
                literal.Append('%').Append(b.ToString("X2", CultureInfo.InvariantCulture));
            }
        }

        return literal.ToString();
    }

    /// <summary>One row of the reply (bcbFocus.R3): a missing field, or one of the wrong type, is upstream.</summary>
    private static Expectation Row(Item row)
    {
        string surveyDate = row.Text("Data");
        if (IsoDate.ParseDay(surveyDate) is null)
        {
            throw Item.Mismatch(Fn);
        }

        return new Expectation(
            row.Text("Indicador"),
            row.OptText("IndicadorDetalhe"),
            surveyDate,
            row.Text("DataReferencia"),
            row.DecimalText("Media"),
            row.DecimalText("Mediana"),
            row.DecimalText("DesvioPadrao"),
            row.OptDecimalText("Minimo"),
            row.OptDecimalText("Maximo"),
            row.OptCount("numeroRespondentes"),
            row.OptCount("baseCalculo") ?? throw Item.Mismatch(Fn));
    }
}
