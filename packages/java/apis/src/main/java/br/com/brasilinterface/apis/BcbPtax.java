package br.com.brasilinterface.apis;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.Locale;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** The Banco Central PTAX closing rate of a currency on a day (spec domain {@code bcbPtax}). */
public final class BcbPtax {
  private static final String FN = "bcbPtax.getRate";
  private static final String BASE = "https://olinda.bcb.gov.br";
  // The closing bulletin (bcbPtax.R4).
  private static final String CLOSING = "Fechamento PTAX";
  private static final Pattern THREE_LETTERS = Pattern.compile("[A-Za-z]{3}");
  private static final DateTimeFormatter MDY =
      DateTimeFormatter.ofPattern("MM-dd-uuuu", Locale.ROOT);

  private BcbPtax() {}

  /**
   * The closing rate of one day: the ISO date asked for, the currency code, and the buy and sell
   * rates as decimal text.
   */
  public record PtaxRate(String date, String currency, String buy, String sell) {}

  /** The closing PTAX rate of {@code currency} on {@code date}, or empty when there is none. */
  public static Optional<PtaxRate> getRate(@Nullable String currency, @Nullable String date) {
    return getRate(currency, date, ClientOptions.builder().build());
  }

  /** As {@link #getRate(String, String)}, with the client options. */
  public static Optional<PtaxRate> getRate(
      @Nullable String currency, @Nullable String date, ClientOptions options) {
    Http.Client client = Http.clientOf(FN, BASE, options);
    String code = currencyOf(currency);
    LocalDate day =
        BcbSgs.dayOf(date)
            .orElseThrow(
                () ->
                    Http.invalidInput(FN, "date", "bcbPtax.R2", FN + ": date is not an ISO date"));
    String path =
        "/olinda/servico/PTAX/versao/v1/odata/"
            + "CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)"
            + "?@moeda='"
            + code
            + "'&@dataCotacao='"
            + MDY.format(day)
            + "'&$format=json";
    Object body = Http.getJsonKeepingNumbers(client, path, "bcbPtax.R6");
    return closingOf(body)
        .map(
            row ->
                new PtaxRate(
                    day.toString(),
                    code,
                    row.decimal("cotacaoCompra"),
                    row.decimal("cotacaoVenda")));
  }

  /**
   * The currency code (bcbPtax.R1): text of at most 256 code points (C-NORM-8), trimmed, and three
   * ASCII letters, upper-cased.
   */
  private static String currencyOf(@Nullable String value) {
    if (!Text.withinCap(value)) {
      throw Http.invalidArgument(
          FN, "currency", "bcbPtax.R1", FN + ": currency is over 256 code points");
    }
    if (value == null || !Text.wellFormed(value)) {
      throw Http.invalidInput(FN, "currency", "bcbPtax.R1", FN + ": currency is not valid text");
    }
    String code = Text.trimmed(value);
    if (!THREE_LETTERS.matcher(code).matches()) {
      throw Http.invalidArgument(
          FN, "currency", "bcbPtax.R1", FN + ": currency is not three ASCII letters");
    }
    return code.toUpperCase(Locale.ROOT);
  }

  /**
   * The latest closing bulletin of a reply (bcbPtax.R4), or empty when it has none (R5). Every
   * row's bulletin and time are read, so a row without them is upstream.
   */
  private static Optional<Item> closingOf(Object body) {
    @Nullable Item best = null;
    String bestTime = "";
    for (Item row : new Item(FN, body).items("value")) {
      String bulletin = row.text("tipoBoletim");
      String time = row.text("dataHoraCotacao");
      if (CLOSING.equals(bulletin) && (best == null || time.compareTo(bestTime) > 0)) {
        best = row;
        bestTime = time;
      }
    }
    return Optional.ofNullable(best);
  }
}
