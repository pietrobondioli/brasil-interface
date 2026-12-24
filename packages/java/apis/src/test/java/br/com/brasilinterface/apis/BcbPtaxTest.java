package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.time.Duration;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.function.Executable;

/** PTAX reads against a loopback server: the argument checks, the closing bulletin, and errors. */
class BcbPtaxTest {
  private static final String PREFIX =
      "GET /olinda/servico/PTAX/versao/v1/odata/"
          + "CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)"
          + "?@moeda='USD'&@dataCotacao='03-15-2024'&$format=json HTTP/1.1";
  private static final String CLOSING =
      "{\"cotacaoCompra\":4.9931,\"cotacaoVenda\":4.9937,"
          + "\"dataHoraCotacao\":\"2024-03-15 15:16:04.201\",\"tipoBoletim\":\"Fechamento PTAX\"}";
  private static final String CLOSING_TEXT = "\"tipoBoletim\":\"Fechamento PTAX\"";

  private static ClientOptions at(LocalServer server) {
    return ClientOptions.builder().baseUrl(server.url()).timeout(Duration.ofSeconds(2)).build();
  }

  private static String ok(String body) {
    return "HTTP/1.1 200 OK\r\nContent-Length: " + body.length() + "\r\n\r\n" + body;
  }

  @Test
  void theClosingBulletinGivesTheRateWithItsDecimalText() throws Exception {
    String body =
        "{\"value\":[{\"tipoBoletim\":\"Abertura\",\"dataHoraCotacao\":\"2024-03-15 10:00\"},"
            + CLOSING
            + "]}";
    try (LocalServer server = new LocalServer(LocalServer.reply(ok(body)))) {
      assertEquals(
          Optional.of(new BcbPtax.PtaxRate("2024-03-15", "USD", "4.9931", "4.9937")),
          BcbPtax.getRate(" usd ", "2024-03-15", at(server)));
      assertEquals(PREFIX, server.requestLines().get(0));
    }
  }

  @Test
  void theLatestClosingBulletinWinsWhateverItsPosition() throws Exception {
    String later = CLOSING;
    String earlier =
        "{\"cotacaoCompra\":13.50,\"cotacaoVenda\":13.0,"
            + "\"dataHoraCotacao\":\"2024-03-15 09:00:00.000\","
            + CLOSING_TEXT
            + "}";
    String body = "{\"value\":[" + later + "," + earlier + "]}";
    try (LocalServer server = new LocalServer(LocalServer.reply(ok(body)))) {
      assertEquals(
          Optional.of(new BcbPtax.PtaxRate("2024-03-15", "USD", "4.9931", "4.9937")),
          BcbPtax.getRate("USD", "2024-03-15", at(server)));
    }
    try (LocalServer server =
        new LocalServer(LocalServer.reply(ok("{\"value\":[" + earlier + "]}")))) {
      assertEquals(
          Optional.of(new BcbPtax.PtaxRate("2024-03-15", "USD", "13.5", "13")),
          BcbPtax.getRate("USD", "2024-03-15", at(server)));
    }
  }

  @Test
  void replyWithoutClosingBulletinIsNone() throws Exception {
    String body = "{\"value\":[{\"tipoBoletim\":\"Intermediario\",\"dataHoraCotacao\":\"x\"}]}";
    try (LocalServer server = new LocalServer(LocalServer.reply(ok(body)))) {
      assertEquals(Optional.empty(), BcbPtax.getRate("USD", "2024-03-15", at(server)));
    }
  }

  @Test
  void currencyNotThreeAsciiLettersIsInvalidArgument() {
    for (String bad : new String[] {"", "US", "US D", "U1D", "USDX"}) {
      BrasilInterfaceApiException error =
          assertThrows(
              BrasilInterfaceApiException.class,
              () -> BcbPtax.getRate(bad, "2024-03-15", ClientOptions.builder().build()));
      assertEquals(ApiErrorKind.INVALID_ARGUMENT, error.getKind(), bad);
      assertEquals(Optional.of("currency"), error.getField(), bad);
    }
  }

  @Test
  void currencyNotTextOrNotWellFormedIsInvalidInputAndOverTheCapIsInvalidArgument() {
    assertKind(ApiErrorKind.INVALID_INPUT, () -> BcbPtax.getRate(null, "2024-03-15"));
    assertKind(ApiErrorKind.INVALID_INPUT, () -> BcbPtax.getRate("U\uD800D", "2024-03-15"));
    assertKind(ApiErrorKind.INVALID_ARGUMENT, () -> BcbPtax.getRate("A".repeat(257), "2024-03-15"));
  }

  @Test
  void dateThatIsNoRealDayIsInvalidInputNamingTheDate() {
    for (String bad : new String[] {null, "2024-02-30", "2024-3-15"}) {
      BrasilInterfaceApiException error =
          assertThrows(BrasilInterfaceApiException.class, () -> BcbPtax.getRate("USD", bad));
      assertEquals(ApiErrorKind.INVALID_INPUT, error.getKind(), String.valueOf(bad));
      assertEquals(Optional.of("date"), error.getField(), String.valueOf(bad));
    }
  }

  @Test
  void badOptionsAreCheckedBeforeTheArguments() {
    ClientOptions zero = ClientOptions.builder().timeout(Duration.ZERO).build();
    assertKind(ApiErrorKind.INVALID_ARGUMENT, () -> BcbPtax.getRate(null, "2024-02-30", zero));
    assertKind(ApiErrorKind.INVALID_ARGUMENT, () -> BcbPtax.getRate(null, null, zero));
  }

  @Test
  void replyWithUnknownShapeIsUpstream() throws Exception {
    String[] bodies = {
      "{}",
      "{\"value\":5}",
      "{\"value\":[5]}",
      "{\"value\":[{" + CLOSING_TEXT + ",\"dataHoraCotacao\":7,\"cotacaoCompra\":1}]}",
      "{\"value\":[{" + CLOSING_TEXT + ",\"dataHoraCotacao\":\"x\",\"cotacaoCompra\":1}]}",
      "{\"value\":[{"
          + CLOSING_TEXT
          + ",\"dataHoraCotacao\":\"x\","
          + "\"cotacaoCompra\":1,\"cotacaoVenda\":1e-07}]}",
    };
    for (String body : bodies) {
      try (LocalServer server = new LocalServer(LocalServer.reply(ok(body)))) {
        BrasilInterfaceApiException error =
            assertThrows(
                BrasilInterfaceApiException.class,
                () -> BcbPtax.getRate("USD", "2024-03-15", at(server)));
        assertEquals(ApiErrorKind.UPSTREAM, error.getKind(), body);
      }
    }
  }

  @Test
  void notFoundReplyIsNotFound() throws Exception {
    String text = "nao existe";
    String raw = "HTTP/1.1 404 Not Found\r\nContent-Length: " + text.length() + "\r\n\r\n" + text;
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      assertKind(ApiErrorKind.NOT_FOUND, () -> BcbPtax.getRate("USD", "2024-03-15", at(server)));
    }
  }

  private static void assertKind(ApiErrorKind kind, Executable call) {
    BrasilInterfaceApiException error = assertThrows(BrasilInterfaceApiException.class, call);
    assertEquals(kind, error.getKind());
  }
}
