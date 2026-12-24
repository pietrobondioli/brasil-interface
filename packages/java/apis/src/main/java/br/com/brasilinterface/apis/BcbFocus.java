package br.com.brasilinterface.apis;

import java.nio.charset.StandardCharsets;
import java.util.HexFormat;
import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** The Banco Central Focus annual market expectations (spec domain {@code bcbFocus}). */
public final class BcbFocus {
  private static final String FN = "bcbFocus.getExpectations";
  private static final String BASE = "https://olinda.bcb.gov.br";
  private static final String PATH =
      "/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais";
  // The characters a query value keeps as they are (RFC 3986, unreserved).
  private static final Pattern UNRESERVED = Pattern.compile("[A-Za-z0-9._~-]");

  private BcbFocus() {}

  /**
   * One annual row of a survey. The decimals are texts, as the BCB writes them ({@code mean}, and
   * the rest); {@code detail}, {@code min}, {@code max} and {@code respondents} are empty when the
   * reply sends null.
   */
  public record Expectation(
      String indicator,
      Optional<String> detail,
      String surveyDate,
      String referenceYear,
      String mean,
      String median,
      String standardDeviation,
      Optional<String> min,
      Optional<String> max,
      Optional<Long> respondents,
      long baseCount) {}

  /** Every annual row of one indicator, newest survey first (bcbFocus.R4). */
  public static List<Expectation> getExpectations(@Nullable String indicator) {
    return getExpectations(indicator, ClientOptions.builder().build());
  }

  /** As {@link #getExpectations(String)}, with the client options. */
  public static List<Expectation> getExpectations(
      @Nullable String indicator, ClientOptions options) {
    Http.Client client = Http.clientOf(FN, BASE, options);
    String path =
        PATH
            + "?$filter=Indicador%20eq%20%27"
            + literalOf(indicatorOf(indicator))
            + "%27&$orderby=Data%20desc,DataReferencia%20desc&$format=json";
    Object body = Http.getJsonKeepingNumbers(client, path, "bcbFocus.R6");
    return new Item(FN, body).items("value").stream().map(BcbFocus::expectationOf).toList();
  }

  /** The indicator after trim (bcbFocus.R1): text of at most 256 code points, not empty. */
  private static String indicatorOf(@Nullable String value) {
    if (!Text.withinCap(value)) {
      throw Http.invalidArgument(
          FN, "indicator", "bcbFocus.R1", FN + ": indicator is over 256 code points");
    }
    if (value == null || !Text.wellFormed(value)) {
      throw Http.invalidInput(FN, "indicator", "bcbFocus.R1", FN + ": indicator is not valid text");
    }
    String text = Text.trimmed(value);
    if (text.isEmpty()) {
      throw Http.invalidArgument(FN, "indicator", "bcbFocus.R1", FN + ": indicator is empty");
    }
    return text;
  }

  /**
   * The OData string literal of the indicator (bcbFocus.R2): each quote doubled, then the UTF-8
   * bytes that are not unreserved written as %XX.
   */
  private static String literalOf(String text) {
    StringBuilder out = new StringBuilder();
    for (byte b : text.replace("'", "''").getBytes(StandardCharsets.UTF_8)) {
      int v = b & 0xff;
      if (v < 0x80 && UNRESERVED.matcher(String.valueOf((char) v)).matches()) {
        out.append((char) v);
      } else {
        out.append('%').append(HexFormat.of().withUpperCase().toHexDigits(b));
      }
    }
    return out.toString();
  }

  /** One row of the reply (bcbFocus.R3): a missing field, or one of the wrong type, is upstream. */
  private static Expectation expectationOf(Item row) {
    String surveyDate = row.text("Data");
    if (BcbSgs.dayOf(surveyDate).isEmpty()) {
      throw Http.mismatch(FN);
    }
    return new Expectation(
        row.text("Indicador"),
        row.optText("IndicadorDetalhe"),
        surveyDate,
        row.text("DataReferencia"),
        row.decimal("Media"),
        row.decimal("Mediana"),
        row.decimal("DesvioPadrao"),
        row.optDecimal("Minimo"),
        row.optDecimal("Maximo"),
        row.optWhole("numeroRespondentes"),
        row.optWhole("baseCalculo").orElseThrow(() -> Http.mismatch(FN)));
  }
}
