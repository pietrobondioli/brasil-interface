package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.function.Executable;

/**
 * The request target, the base URL refusals, the Retry-After rules and the replies that go wrong on
 * the wire.
 */
class HttpWireTest {
  private static final Duration TWO_SECONDS = Duration.ofSeconds(2);
  private static final String OK = "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok";

  private static Http.Client client(String url, Duration timeout) {
    return Http.clientOf(
        "t.get",
        "http://unused.invalid",
        ClientOptions.builder().baseUrl(url).timeout(timeout).build());
  }

  private static void assertKind(ApiErrorKind kind, Executable call) {
    assertEquals(kind, assertThrows(BrasilInterfaceApiException.class, call).getKind());
  }

  @Test
  void urlCharsThatJavaRefusesArePercentEncodedInTheTarget() throws Exception {
    try (LocalServer server = new LocalServer(LocalServer.reply(OK))) {
      Http.get(client(server.url() + "/a\"<>^`{|}[]b", TWO_SECONDS), "/x");
      assertEquals(
          "GET /a%22%3C%3E%5E%60%7B%7C%7D%5B%5Db/x HTTP/1.1", server.requestLines().get(0));
    }
  }

  private static Http.Client clientOf(String url) {
    return Http.clientOf(
        "t.get", "http://unused.invalid", ClientOptions.builder().baseUrl(url).build());
  }

  @Test
  void baseUrlWithUserInfoBackslashBadPortOrDotSegmentIsRefusedAndNeverShowsTheUserInfo() {
    for (String url :
        List.of(
            "http://user@127.0.0.1:1",
            "http://user:secret@127.0.0.1:1",
            "http://127.0.0.1:1\\x",
            "http://127.0.0.1:1/a\\b",
            "http://127.0.0.1:08080",
            "http://127.0.0.1:",
            "http://127.0.0.1:65536",
            "http://127.0.0.1:1/a/../b",
            "http://127.0.0.1:1/%2e%2E/b",
            "http://a%41.test")) {
      BrasilInterfaceApiException error =
          assertThrows(BrasilInterfaceApiException.class, () -> clientOf(url));
      assertEquals(ApiErrorKind.INVALID_ARGUMENT, error.getKind(), url);
      assertFalse(String.valueOf(error.getMessage()).contains("secret"), url);
      assertFalse(String.valueOf(error.getMessage()).contains("user"), url);
    }
  }

  @Test
  void underscoreHostIsInvalidArgumentBeforeAnyRequest() {
    BrasilInterfaceApiException error =
        assertThrows(BrasilInterfaceApiException.class, () -> clientOf("http://my_host.test:8080"));
    assertEquals(ApiErrorKind.INVALID_ARGUMENT, error.getKind());
    assertTrue(String.valueOf(error.getMessage()).contains("underscore"));
  }

  @Test
  void retryAfterDatesHaveOneOfTheSevenWeekdayNames() {
    assertFalse(RetryAfter.retryAfterOf("Xyz, 06 Nov 1994 08:49:37 GMT").isPresent());
    assertFalse(RetryAfter.retryAfterOf("Xyzday, 06-Nov-94 08:49:37 GMT").isPresent());
    assertFalse(RetryAfter.retryAfterOf("Xyz Nov  6 08:49:37 1994").isPresent());
  }

  @Test
  void twoRetryAfterHeadersGiveNoWait() throws Exception {
    String raw =
        "HTTP/1.1 429 Slow\r\nRetry-After: 5\r\nRetry-After: 7\r\nContent-Length: 0\r\n\r\n";
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      BrasilInterfaceApiException error =
          assertThrows(
              BrasilInterfaceApiException.class,
              () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
      assertEquals(ApiErrorKind.RATE_LIMITED, error.getKind());
      assertFalse(error.getRetryAfter().isPresent());
    }
  }

  @Test
  void stalledBodyOf429IsDecidedByItsStatusAtOnce() throws Exception {
    LocalServer.Script stall =
        out -> {
          out.write(
              "HTTP/1.1 429 Slow\r\nRetry-After: 3\r\nContent-Length: 100\r\n\r\n"
                  .getBytes(StandardCharsets.UTF_8));
          out.flush();
          Thread.sleep(5_000);
        };
    try (LocalServer server = new LocalServer(stall)) {
      long started = System.nanoTime();
      BrasilInterfaceApiException error =
          assertThrows(
              BrasilInterfaceApiException.class,
              () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
      assertEquals(ApiErrorKind.RATE_LIMITED, error.getKind());
      assertEquals(Duration.ofSeconds(3), error.getRetryAfter().orElseThrow());
      assertTrue(Duration.ofNanos(System.nanoTime() - started).compareTo(TWO_SECONDS) < 0);
    }
  }

  @Test
  void stalledBodyOf500IsUpstreamAtOnceWithNoRetry() throws Exception {
    LocalServer.Script stall =
        out -> {
          out.write(
              "HTTP/1.1 500 Bad\r\nContent-Length: 100\r\n\r\n[".getBytes(StandardCharsets.UTF_8));
          out.flush();
          Thread.sleep(5_000);
        };
    try (LocalServer server = new LocalServer(stall)) {
      long started = System.nanoTime();
      assertKind(ApiErrorKind.UPSTREAM, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
      assertTrue(Duration.ofNanos(System.nanoTime() - started).compareTo(TWO_SECONDS) < 0);
    }
  }

  @Test
  void chunkedBodyWithoutItsLastChunkIsNetworkAfterRetries() throws Exception {
    String raw = "HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n2\r\n[]\r\n";
    try (LocalServer server =
        new LocalServer(LocalServer.reply(raw), LocalServer.reply(raw), LocalServer.reply(raw))) {
      assertKind(ApiErrorKind.NETWORK, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
    }
  }

  @Test
  void byteOrderMarkIsKeptAsTheFirstCharacter() throws Exception {
    String raw = "HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\n\uFEFF[]";
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      assertEquals('\uFEFF', Http.get(client(server.url(), TWO_SECONDS), "/x").text().charAt(0));
    }
  }
}
