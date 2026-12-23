package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.UnknownHostException;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.junit.jupiter.api.function.Executable;

/** The requests to a host with an underscore, which go through HttpURLConnection (DEC-350). */
class HttpUnderscoreHostTest {
  private static final String OK = "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok";
  private static final Duration TWO_SECONDS = Duration.ofSeconds(2);

  private static Http.Client client(String url, Duration timeout) {
    return Http.clientOf(
        "t.get",
        "http://unused.invalid",
        ClientOptions.builder().baseUrl(url).timeout(timeout).build());
  }

  private static void assertKind(ApiErrorKind kind, Executable call) {
    assertEquals(kind, assertThrows(BrasilInterfaceApiException.class, call).getKind());
  }

  // A host with an underscore: java.net.http refuses it, so the request goes through
  // HttpURLConnection. The name needs the system resolver to map *.localhost to loopback, so these
  // tests are skipped where it does not.
  private static final String UNDERSCORE_HOST = "http://my_host.localhost";

  private static boolean underscoreHostResolves() {
    try {
      for (InetAddress address : InetAddress.getAllByName("my_host.localhost")) {
        if (!address.isLoopbackAddress()) {
          return false;
        }
      }
      return true;
    } catch (UnknownHostException e) {
      return false;
    }
  }

  private static String underscoreUrl(LocalServer server) {
    return UNDERSCORE_HOST + server.url().substring("http://127.0.0.1".length());
  }

  @Test
  @Timeout(20)
  void underscoreHostIsSentThroughUrlConnection() throws Exception {
    assumeTrue(underscoreHostResolves());
    try (LocalServer server = new LocalServer(LocalServer.reply(OK))) {
      assertEquals("ok", Http.get(client(underscoreUrl(server), TWO_SECONDS), "/x").text());
      assertEquals("GET /x HTTP/1.1", server.requestLines().get(0));
    }
  }

  @Test
  @Timeout(20)
  void underscoreHostKeepsTheLimitsAndTheDeadline() throws Exception {
    assumeTrue(underscoreHostResolves());
    int size = 10 * 1024 * 1024 + 1;
    LocalServer.Script big =
        out -> {
          out.write(
              ("HTTP/1.1 200 OK\r\nContent-Length: " + size + "\r\n\r\n")
                  .getBytes(StandardCharsets.US_ASCII));
          out.write(new byte[size]);
        };
    try (LocalServer server = new LocalServer(big)) {
      assertKind(
          ApiErrorKind.UPSTREAM, () -> Http.get(client(underscoreUrl(server), TWO_SECONDS), "/x"));
    }
    LocalServer.Script slow = LocalServer.after(1500, LocalServer.reply(OK));
    try (LocalServer server = new LocalServer(slow, slow, slow)) {
      assertKind(
          ApiErrorKind.TIMEOUT,
          () -> Http.get(client(underscoreUrl(server), Duration.ofMillis(300)), "/x"));
      assertEquals(3, server.connections());
    }
  }

  @Test
  @Timeout(20)
  void underscoreHostReplyThatOutlastsTheDeadlineIsTimeout() throws Exception {
    assumeTrue(underscoreHostResolves());
    // Each gap is within the limit, so only the whole-exchange deadline can end it.
    LocalServer.Script trickle =
        out -> {
          out.write(
              "HTTP/1.1 200 OK\r\nContent-Length: 4\r\n\r\no".getBytes(StandardCharsets.UTF_8));
          out.flush();
          for (String rest : new String[] {"k", "a", "b"}) {
            Thread.sleep(120);
            out.write(rest.getBytes(StandardCharsets.UTF_8));
            out.flush();
          }
        };
    try (LocalServer server = new LocalServer(trickle, trickle, trickle)) {
      assertKind(
          ApiErrorKind.TIMEOUT,
          () -> Http.get(client(underscoreUrl(server), Duration.ofMillis(200)), "/x"));
    }
  }

  @Test
  @Timeout(20)
  void underscoreHostRateLimitedKeepsItsRetryAfter() throws Exception {
    assumeTrue(underscoreHostResolves());
    String raw = "HTTP/1.1 429 Slow\r\nRetry-After: 30\r\nContent-Length: 0\r\n\r\n";
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      BrasilInterfaceApiException error =
          assertThrows(
              BrasilInterfaceApiException.class,
              () -> Http.get(client(underscoreUrl(server), TWO_SECONDS), "/x"));
      assertEquals(ApiErrorKind.RATE_LIMITED, error.getKind());
      assertEquals(Duration.ofSeconds(30), error.getRetryAfter().orElseThrow());
      assertEquals(1, server.connections());
    }
  }

  @Test
  @Timeout(20)
  void underscoreHostInterruptedBeforeTheRequestIsNetwork() throws Exception {
    assumeTrue(underscoreHostResolves());
    try (LocalServer server = new LocalServer()) {
      Thread.currentThread().interrupt();
      try {
        assertKind(
            ApiErrorKind.NETWORK, () -> Http.get(client(underscoreUrl(server), TWO_SECONDS), "/x"));
      } finally {
        Thread.interrupted();
      }
    }
  }

  @Test
  @Timeout(20)
  void underscoreHostWithNothingListeningIsNetworkAfterRetries() throws Exception {
    assumeTrue(underscoreHostResolves());
    int port;
    try (ServerSocket free = new ServerSocket(0)) {
      port = free.getLocalPort();
    }
    String url = UNDERSCORE_HOST + ":" + port;
    assertKind(ApiErrorKind.NETWORK, () -> Http.get(client(url, TWO_SECONDS), "/x"));
  }
}
