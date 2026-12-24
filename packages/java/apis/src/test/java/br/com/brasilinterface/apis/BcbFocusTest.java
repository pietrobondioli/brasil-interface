package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.time.Duration;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.function.Executable;

/** Focus reads against a loopback server: the indicator, the rows, and each reply shape. */
class BcbFocusTest {
  private static final String PREFIX =
      "GET /olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?";
  private static final String SUFFIX =
      "&$orderby=Data%20desc,DataReferencia%20desc&$format=json HTTP/1.1";
  private static final String ROW =
      "{\"Indicador\":\"IPCA\",\"IndicadorDetalhe\":null,\"Data\":\"2026-12-18\","
          + "\"DataReferencia\":\"2030\",\"Media\":13.50,\"Mediana\":13.0,"
          + "\"DesvioPadrao\":0.5804,\"Minimo\":3.0,\"Maximo\":6.78,"
          + "\"numeroRespondentes\":118,\"baseCalculo\":0}";
  private static final BcbFocus.Expectation EXPECTED =
      new BcbFocus.Expectation(
          "IPCA",
          Optional.empty(),
          "2026-12-18",
          "2030",
          "13.5",
          "13",
          "0.5804",
          Optional.of("3"),
          Optional.of("6.78"),
          Optional.of(118L),
          0L);

  private static ClientOptions at(LocalServer server) {
    return ClientOptions.builder().baseUrl(server.url()).timeout(Duration.ofSeconds(2)).build();
  }

  private static String ok(String body) {
    return "HTTP/1.1 200 OK\r\nContent-Length: " + body.length() + "\r\n\r\n" + body;
  }

  private static String reply(String row) {
    return "{\"value\":[" + row + "]}";
  }

  /** The row with one field replaced by a JSON value. */
  private static String with(String key, String json) {
    return ROW.replaceFirst("\"" + key + "\":[^,}]*", "\"" + key + "\":" + json);
  }

  /** The row with one field taken out, with the comma before it. Never the first field. */
  private static String without(String key) {
    return ROW.replaceFirst(",\"" + key + "\":[^,}]*", "");
  }

  @Test
  void theRowsKeepTheirDecimalTextAndTheirNulls() throws Exception {
    String nulls =
        with("Minimo", "null")
            .replaceFirst("\"Maximo\":[^,}]*", "\"Maximo\":null")
            .replaceFirst("\"numeroRespondentes\":[^,}]*", "\"numeroRespondentes\":null");
    try (LocalServer server = new LocalServer(LocalServer.reply(ok(reply(ROW))))) {
      assertEquals(List.of(EXPECTED), BcbFocus.getExpectations("IPCA", at(server)));
    }
    try (LocalServer server = new LocalServer(LocalServer.reply(ok(reply(nulls))))) {
      BcbFocus.Expectation row = BcbFocus.getExpectations("IPCA", at(server)).get(0);
      assertEquals(Optional.empty(), row.min());
      assertEquals(Optional.empty(), row.max());
      assertEquals(Optional.empty(), row.respondents());
    }
  }

  @Test
  void detailTextIsKept() throws Exception {
    String row = with("IndicadorDetalhe", "\"Taxa\"");
    try (LocalServer server = new LocalServer(LocalServer.reply(ok(reply(row))))) {
      assertEquals(
          Optional.of("Taxa"), BcbFocus.getExpectations("IPCA", at(server)).get(0).detail());
    }
  }

  @Test
  void anEmptyListIsNoRows() throws Exception {
    try (LocalServer server = new LocalServer(LocalServer.reply(ok("{\"value\":[]}")))) {
      assertEquals(List.of(), BcbFocus.getExpectations("XYZ", at(server)));
    }
  }

  @Test
  void indicatorIsEncodedAsLiteral() throws Exception {
    try (LocalServer server = new LocalServer(LocalServer.reply(ok("{\"value\":[]}")))) {
      BcbFocus.getExpectations("  IPCA'X é ", at(server));
      assertEquals(
          PREFIX + "$filter=Indicador%20eq%20%27IPCA%27%27X%20%C3%A9%27" + SUFFIX,
          server.requestLines().get(0));
    }
  }

  @Test
  void anIndicatorThatIsNotTextOrIsEmptyOrTooLongIsRejected() {
    assertKind(ApiErrorKind.INVALID_INPUT, () -> BcbFocus.getExpectations(null));
    assertKind(ApiErrorKind.INVALID_INPUT, () -> BcbFocus.getExpectations("IPCA\uD800"));
    assertKind(ApiErrorKind.INVALID_ARGUMENT, () -> BcbFocus.getExpectations("x".repeat(257)));
    assertKind(ApiErrorKind.INVALID_ARGUMENT, () -> BcbFocus.getExpectations(" \u0085\u3000 "));
    assertKind(
        ApiErrorKind.INVALID_ARGUMENT,
        () ->
            BcbFocus.getExpectations(
                "IPCA", ClientOptions.builder().timeout(Duration.ZERO).build()));
  }

  @Test
  void rowsOutsideTheShapeAreUpstream() throws Exception {
    String[] rows = {
      with("Data", "\"2026-02-30\""),
      with("Data", "\"2026-1-05\""),
      with("Indicador", "null"),
      with("IndicadorDetalhe", "5"),
      with("numeroRespondentes", "1.5"),
      with("baseCalculo", "\"10\""),
      with("baseCalculo", "null"),
      with("Media", "1e-07"),
      with("Media", "\"13.5\""),
      without("Minimo"),
      without("baseCalculo"),
      without("IndicadorDetalhe"),
    };
    for (String row : rows) {
      try (LocalServer server = new LocalServer(LocalServer.reply(ok(reply(row))))) {
        assertKind(ApiErrorKind.UPSTREAM, () -> BcbFocus.getExpectations("IPCA", at(server)));
      }
    }
  }

  @Test
  void replyWithoutValuesIsUpstream() throws Exception {
    String[] bodies = {"{}", "{\"value\":5}", "{\"value\":[5]}", "fora do formato"};
    for (String body : bodies) {
      try (LocalServer server = new LocalServer(LocalServer.reply(ok(body)))) {
        assertKind(ApiErrorKind.UPSTREAM, () -> BcbFocus.getExpectations("IPCA", at(server)));
      }
    }
  }

  private static void assertKind(ApiErrorKind kind, Executable call) {
    BrasilInterfaceApiException error = assertThrows(BrasilInterfaceApiException.class, call);
    assertEquals(kind, error.getKind());
  }
}
