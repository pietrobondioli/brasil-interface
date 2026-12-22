package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.time.Duration;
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

  private static void assertKind(ApiErrorKind kind, Executable call) {
    assertEquals(kind, assertThrows(BrasilInterfaceApiException.class, call).getKind());
  }
}
