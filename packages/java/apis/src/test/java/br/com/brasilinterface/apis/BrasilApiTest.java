package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.time.Duration;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.function.Executable;

/** BrasilAPI argument checks, which raise before any request, and a 400 that has no refusal. */
class BrasilApiTest {
  @Test
  void yearOrCityIdOutsideItsRangeIsInvalidArgument() {
    assertKind(ApiErrorKind.INVALID_ARGUMENT, () -> BrasilApi.holidays(2200));
    assertKind(ApiErrorKind.INVALID_ARGUMENT, () -> BrasilApi.cptec(Long.MAX_VALUE));
  }

  @Test
  void domainLongerThan253CharactersIsInvalidArgument() {
    String longest = "a".repeat(251) + ".br";
    assertKind(ApiErrorKind.INVALID_ARGUMENT, () -> BrasilApi.registroBrAvailability(longest));
  }

  @Test
  void http400WithNoRefusalIsUpstream() throws Exception {
    String refused = "HTTP/1.1 400 Bad Request\r\nContent-Length: 2\r\n\r\n{}";
    try (LocalServer server = new LocalServer(LocalServer.reply(refused))) {
      ClientOptions options =
          ClientOptions.builder().baseUrl(server.url()).timeout(Duration.ofSeconds(2)).build();
      assertKind(ApiErrorKind.UPSTREAM, () -> BrasilApi.ncm("84713012", options));
    }
  }

  @Test
  void longRunOfZerosIsTrimmedAtTheEndOnly() throws Exception {
    String zeros = "0".repeat(100_000);
    String body =
        "[{\"nome\":\"Long\",\"valor\":2."
            + zeros
            + "},{\"nome\":\"Digits\",\"valor\":2."
            + zeros
            + "1}]";
    String ok = "HTTP/1.1 200 OK\r\nContent-Length: " + body.length() + "\r\n\r\n" + body;
    try (LocalServer server = new LocalServer(LocalServer.reply(ok))) {
      ClientOptions options =
          ClientOptions.builder().baseUrl(server.url()).timeout(Duration.ofSeconds(5)).build();
      List<BrasilApi.Rate> rates = BrasilApi.rates(options);
      assertEquals("2." + zeros + "1", rates.get(0).value());
      assertEquals("2", rates.get(1).value());
    }
  }

  private static void assertKind(ApiErrorKind kind, Executable call) {
    assertEquals(kind, assertThrows(BrasilInterfaceApiException.class, call).getKind());
  }
}
