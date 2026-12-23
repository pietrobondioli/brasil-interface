package br.com.brasilinterface.apis;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.ZoneOffset;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.junit.jupiter.api.function.Executable;

/** The transport against a loopback server: replies, retries, the deadline and the error kinds. */
class HttpTest {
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

  @Test
  void readsChunkedRepliesWithChunkExtensions() throws Exception {
    String raw =
        "HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
            + "5;ext=1\r\nhello\r\n6\r\n world\r\n0\r\n\r\n";
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      assertEquals("hello world", Http.get(client(server.url(), TWO_SECONDS), "/x").text());
    }
  }

  @Test
  void readsContentLengthAndUntilEndReplies() throws Exception {
    try (LocalServer server = new LocalServer(LocalServer.reply(OK))) {
      assertEquals("ok", Http.get(client(server.url(), TWO_SECONDS), "/x").text());
    }
    try (LocalServer server = new LocalServer(LocalServer.reply("HTTP/1.0 200 OK\r\n\r\nhi"))) {
      assertEquals("hi", Http.get(client(server.url(), TWO_SECONDS), "/x").text());
    }
  }

  @Test
  void sendsTheRequestLineAndTheQuery() throws Exception {
    try (LocalServer server = new LocalServer(LocalServer.reply(OK))) {
      Http.get(client(server.url() + "/base", TWO_SECONDS), "/dados?a=1&b=2");
      assertEquals("GET /base/dados?a=1&b=2 HTTP/1.1", server.requestLines().get(0));
    }
  }

  @Test
  void returnsA404AndLeavesItToTheCaller() throws Exception {
    String raw = "HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n";
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      assertEquals(404, Http.get(client(server.url(), TWO_SECONDS), "/x").status());
    }
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      assertKind(
          ApiErrorKind.NOT_FOUND, () -> Http.getJson(client(server.url(), TWO_SECONDS), "/x"));
    }
  }

  @Test
  void redirectIsUpstreamWithoutRetry() throws Exception {
    String raw = "HTTP/1.1 302 Found\r\nLocation: http://127.0.0.1:1/\r\nContent-Length: 0\r\n\r\n";
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      assertKind(ApiErrorKind.UPSTREAM, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
      assertEquals(1, server.connections());
    }
  }

  @Test
  void serverErrorIsRetriedTwiceThenUpstream() throws Exception {
    String raw = "HTTP/1.1 503 Busy\r\nContent-Length: 0\r\n\r\n";
    try (LocalServer server =
        new LocalServer(LocalServer.reply(raw), LocalServer.reply(raw), LocalServer.reply(raw))) {
      assertKind(ApiErrorKind.UPSTREAM, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
      assertEquals(3, server.connections());
    }
  }

  @Test
  void retryThatSucceedsGivesTheReply() throws Exception {
    String busy = "HTTP/1.1 502 Bad\r\nContent-Length: 0\r\n\r\n";
    try (LocalServer server = new LocalServer(LocalServer.reply(busy), LocalServer.reply(OK))) {
      assertEquals("ok", Http.get(client(server.url(), TWO_SECONDS), "/x").text());
      assertEquals(2, server.connections());
    }
  }

  @Test
  void rateLimitedReplyCarriesItsRetryAfter() throws Exception {
    String raw = "HTTP/1.1 429 Slow\r\nRetry-After: 30\r\nContent-Length: 0\r\n\r\n";
    try (LocalServer server = new LocalServer(LocalServer.reply(raw))) {
      BrasilInterfaceApiException error =
          assertThrows(
              BrasilInterfaceApiException.class,
              () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
      assertEquals(ApiErrorKind.RATE_LIMITED, error.getKind());
      assertEquals(Duration.ofSeconds(30), error.getRetryAfter().orElseThrow());
    }
  }

  @Test
  void tooBigRetryAfterStillGivesRateLimitedWithoutRetryAfter() throws Exception {
    String raw =
        "HTTP/1.1 429 Slow\r\nRetry-After: 99999999999999999999\r\nContent-Length: 0\r\n\r\n";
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
  void retryAfterTakesTheDeltaSecondsAndTheHttpDateForms() {
    assertEquals(Duration.ofSeconds(30), RetryAfter.retryAfterOf("30").orElseThrow());
    assertEquals(Duration.ofSeconds(30), RetryAfter.retryAfterOf(" \t30\t ").orElseThrow());
    assertEquals(
        Duration.ZERO, RetryAfter.retryAfterOf("Wed, 21 Oct 2015 07:28:00 GMT").orElseThrow());
    assertEquals(
        Duration.ZERO, RetryAfter.retryAfterOf("Wednesday, 21-Oct-15 07:28:00 GMT").orElseThrow());
    assertEquals(Duration.ZERO, RetryAfter.retryAfterOf("Wed Oct  7 07:28:00 2015").orElseThrow());
    assertTrue(
        RetryAfter.retryAfterOf("Monday, 06-Nov-45 08:49:37 GMT").orElseThrow().isPositive());
    String later =
        DateTimeFormatter.ofPattern("EEE, dd MMM yyyy HH:mm:ss 'GMT'", Locale.US)
            .format(ZonedDateTime.now(ZoneOffset.UTC).plusSeconds(120));
    long seconds = RetryAfter.retryAfterOf(later).orElseThrow().toSeconds();
    assertTrue(seconds > 100 && seconds <= 120, () -> "retry after " + seconds);
  }

  @Test
  @Timeout(20)
  void longRunsOfSpacesAreReadInLinearTime() {
    // Quadratic time would take minutes here.
    String value = "x" + " ".repeat(200_000) + "x";
    assertThrows(BrasilInterfaceApiException.class, () -> Ibge.getCnae(value));
    assertFalse(RetryAfter.retryAfterOf(value).isPresent());
  }

  @Test
  void retryAfterInNeitherFormIsNoRetryAfter() {
    assertFalse(RetryAfter.retryAfterOf("").isPresent());
    assertFalse(RetryAfter.retryAfterOf("soon").isPresent());
    // Digits too big for a long.
    assertFalse(RetryAfter.retryAfterOf("99999999999999999999").isPresent());
    // The right shape with a day that does not exist, or a month, time or zone that is not one.
    assertFalse(RetryAfter.retryAfterOf("Wed, 31 Feb 2015 07:28:00 GMT").isPresent());
    assertFalse(RetryAfter.retryAfterOf("Sunday, 31-Feb-94 08:49:37 GMT").isPresent());
    assertFalse(RetryAfter.retryAfterOf("Wed Feb 31 07:28:00 2015").isPresent());
    assertFalse(RetryAfter.retryAfterOf("Wed, 21 Foo 2015 07:28:00 GMT").isPresent());
    assertFalse(RetryAfter.retryAfterOf("Wed, 21 Oct 2015 25:28:00 GMT").isPresent());
    assertFalse(RetryAfter.retryAfterOf("Wed, 21 Oct 2015 07:28:00 PST").isPresent());
    // RFC_1123_DATE_TIME would take these; the header forms do not.
    assertFalse(RetryAfter.retryAfterOf("Wed, 7 Oct 2015 07:28:00 GMT").isPresent());
    assertFalse(RetryAfter.retryAfterOf("Wed, 07 Oct 2015 07:28:00 +0000").isPresent());
  }

  @Test
  void replyThatIsNotHttpIsNetworkAfterRetries() throws Exception {
    String junk = "garbage\r\n\r\n";
    try (LocalServer server =
        new LocalServer(
            LocalServer.reply(junk), LocalServer.reply(junk), LocalServer.reply(junk))) {
      assertKind(ApiErrorKind.NETWORK, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
    }
  }

  @Test
  void badChunkSizeIsNetworkAfterRetries() throws Exception {
    String raw = "HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\nzz\r\n";
    try (LocalServer server =
        new LocalServer(LocalServer.reply(raw), LocalServer.reply(raw), LocalServer.reply(raw))) {
      assertKind(ApiErrorKind.NETWORK, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
    }
  }

  @Test
  void connectionThatEndsInsideTheBodyIsNetworkAfterRetries() throws Exception {
    // A body shorter than its Content-Length, and a chunk shorter than its size.
    String short1 = "HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\nabc";
    String short2 = "HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n10\r\nabc";
    try (LocalServer server =
        new LocalServer(
            LocalServer.reply(short1), LocalServer.reply(short1), LocalServer.reply(short1))) {
      assertKind(ApiErrorKind.NETWORK, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
    }
    try (LocalServer server =
        new LocalServer(
            LocalServer.reply(short2), LocalServer.reply(short2), LocalServer.reply(short2))) {
      assertKind(ApiErrorKind.NETWORK, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
    }
  }

  @Test
  void connectionThatEndsBeforeTheReplyIsNetworkAfterRetries() throws Exception {
    try (LocalServer server = new LocalServer()) {
      assertKind(ApiErrorKind.NETWORK, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
    }
  }

  @Test
  void closedPortIsNetwork() throws IOException {
    int port;
    try (ServerSocket free = new ServerSocket(0)) {
      port = free.getLocalPort();
    }
    String url = "http://127.0.0.1:" + port;
    assertKind(ApiErrorKind.NETWORK, () -> Http.get(client(url, TWO_SECONDS), "/x"));
  }

  @Test
  void tlsRequestToPlainServerIsNetwork() throws Exception {
    // The server answers in plain text, which the TLS handshake cannot read: a network failure.
    // It serves every connection the client opens until the test closes it.
    AtomicInteger resets = new AtomicInteger();
    try (ServerSocket plain = new ServerSocket(0, 50, InetAddress.getLoopbackAddress())) {
      Thread server =
          new Thread(
              () -> {
                while (!plain.isClosed()) {
                  try (Socket client = plain.accept()) {
                    client.getOutputStream().write(OK.getBytes(StandardCharsets.UTF_8));
                  } catch (IOException e) {
                    // A client that resets first must not end the server.
                    resets.incrementAndGet();
                  }
                }
              });
      server.setDaemon(true);
      server.start();
      String url = "https://127.0.0.1:" + plain.getLocalPort();
      // The handshake fails at once; the long limit only keeps a loaded machine's first TLS start
      // from reading as a timeout.
      assertKind(ApiErrorKind.NETWORK, () -> Http.get(client(url, Duration.ofSeconds(10)), "/x"));
    }
  }

  @Test
  void slowReplyIsTimeoutAfterRetries() throws Exception {
    Duration half = Duration.ofMillis(500);
    try (LocalServer server =
        new LocalServer(
            LocalServer.after(1500, LocalServer.reply(OK)),
            LocalServer.after(1500, LocalServer.reply(OK)),
            LocalServer.after(1500, LocalServer.reply(OK)))) {
      assertKind(ApiErrorKind.TIMEOUT, () -> Http.get(client(server.url(), half), "/x"));
    }
  }

  @Test
  void headersThenStalledBodyIsTimeoutAfterRetries() throws Exception {
    // The headers come in time; the body never does. The deadline covers the body too.
    LocalServer.Script stall =
        out -> {
          out.write(
              "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n".getBytes(StandardCharsets.UTF_8));
          out.flush();
          Thread.sleep(1500);
          out.write("ok".getBytes(StandardCharsets.UTF_8));
        };
    try (LocalServer server = new LocalServer(stall, stall, stall)) {
      assertKind(
          ApiErrorKind.TIMEOUT, () -> Http.get(client(server.url(), Duration.ofMillis(300)), "/x"));
    }
  }

  @Test
  void replyThatOutlastsTheTimeoutInTotalIsTimeout() throws Exception {
    // Each gap comes within the timeout, but the four bytes take longer than the timeout in total.
    Duration limit = Duration.ofMillis(200);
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
      assertKind(ApiErrorKind.TIMEOUT, () -> Http.get(client(server.url(), limit), "/x"));
    }
  }

  @Test
  void hugeTimeoutIsAcceptedAndCapped() throws Exception {
    try (LocalServer server = new LocalServer(LocalServer.reply(OK))) {
      assertEquals("ok", Http.get(client(server.url(), Duration.ofDays(400_000)), "/x").text());
    }
  }

  @Test
  void interruptBeforeRetryIsNetwork() throws Exception {
    String busy = "HTTP/1.1 503 Busy\r\nContent-Length: 0\r\n\r\n";
    try (LocalServer server = new LocalServer(LocalServer.reply(busy))) {
      Thread.currentThread().interrupt();
      try {
        assertKind(ApiErrorKind.NETWORK, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
      } finally {
        Thread.interrupted();
      }
    }
  }

  @Test
  void requestCountIsThreeOn503AndOneOn429And500() throws Exception {
    String on503 = "HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\n\r\n";
    String on429 = "HTTP/1.1 429 Too Many Requests\r\nRetry-After: 1\r\nContent-Length: 0\r\n\r\n";
    String on500 = "HTTP/1.1 500 Internal Server Error\r\nContent-Length: 0\r\n\r\n";
    try (LocalServer server =
        new LocalServer(
            LocalServer.reply(on503),
            LocalServer.reply(on503),
            LocalServer.reply(on503),
            LocalServer.reply(on503))) {
      assertKind(ApiErrorKind.UPSTREAM, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
      assertEquals(3, server.connections());
    }
    try (LocalServer server = new LocalServer(LocalServer.reply(on429), LocalServer.reply(on429))) {
      assertKind(
          ApiErrorKind.RATE_LIMITED, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
      assertEquals(1, server.connections());
    }
    try (LocalServer server = new LocalServer(LocalServer.reply(on500), LocalServer.reply(on500))) {
      assertKind(ApiErrorKind.UPSTREAM, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
      assertEquals(1, server.connections());
    }
  }

  @Test
  void bodyOverTheLimitOn2xxIsUpstreamWithoutRetry() throws Exception {
    int size = 10 * 1024 * 1024 + 1;
    LocalServer.Script big =
        out -> {
          out.write(
              ("HTTP/1.1 200 OK\r\nContent-Length: " + size + "\r\n\r\n")
                  .getBytes(StandardCharsets.US_ASCII));
          out.write(new byte[size]);
        };
    try (LocalServer server = new LocalServer(big, big, big)) {
      assertKind(ApiErrorKind.UPSTREAM, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
      assertEquals(1, server.connections());
    }
  }

  @Test
  void bodyOfTheLimitExactlyIsRead() throws Exception {
    int size = 10 * 1024 * 1024;
    LocalServer.Script exact =
        out -> {
          out.write(
              ("HTTP/1.1 200 OK\r\nContent-Length: " + size + "\r\n\r\n")
                  .getBytes(StandardCharsets.US_ASCII));
          out.write(new byte[size]);
        };
    try (LocalServer server = new LocalServer(exact)) {
      assertEquals(size, Http.get(client(server.url(), TWO_SECONDS), "/x").text().length());
    }
  }

  @Test
  void bigOr404BodyOverTheLimitIsUpstreamAndNonUtf8IsUpstream() throws Exception {
    // A 404 body is read too (DEC-340), so over the limit it is upstream, not not_found.
    int size = 10 * 1024 * 1024 + 1;
    LocalServer.Script big404 =
        out -> {
          out.write(
              ("HTTP/1.1 404 Not Found\r\nContent-Length: " + size + "\r\n\r\n")
                  .getBytes(StandardCharsets.US_ASCII));
          out.write(new byte[size]);
        };
    try (LocalServer server = new LocalServer(big404)) {
      assertKind(
          ApiErrorKind.UPSTREAM, () -> Http.getJson(client(server.url(), TWO_SECONDS), "/x"));
      assertEquals(1, server.connections());
    }
    LocalServer.Script bad404 =
        out -> {
          out.write(
              "HTTP/1.1 404 Not Found\r\nContent-Length: 1\r\n\r\n"
                  .getBytes(StandardCharsets.US_ASCII));
          out.write(0xff);
        };
    try (LocalServer server = new LocalServer(bad404)) {
      assertKind(
          ApiErrorKind.UPSTREAM, () -> Http.getJson(client(server.url(), TWO_SECONDS), "/x"));
    }
  }

  @Test
  void bodyOf2xxThatIsNotUtf8IsUpstreamWithoutRetry() throws Exception {
    // 0xff can never start a UTF-8 sequence. A replacement character would hide it.
    LocalServer.Script bad =
        out -> {
          out.write(
              "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n".getBytes(StandardCharsets.US_ASCII));
          out.write(new byte[] {'o', (byte) 0xff});
        };
    try (LocalServer server = new LocalServer(bad, bad, bad)) {
      assertKind(ApiErrorKind.UPSTREAM, () -> Http.get(client(server.url(), TWO_SECONDS), "/x"));
      assertEquals(1, server.connections());
    }
  }

  @Test
  void retryAfterIsWholeSecondsAndCappedAt2147483647() {
    assertEquals(
        Duration.ofSeconds(2_147_483_647L), RetryAfter.retryAfterOf("2147483647").orElseThrow());
    assertFalse(RetryAfter.retryAfterOf("2147483648").isPresent());
    assertFalse(RetryAfter.retryAfterOf("9999999999").isPresent());
    // A wait from a date counts the same cap: year 9999 is far beyond 68 years.
    assertFalse(RetryAfter.retryAfterOf("Fri, 31 Dec 9999 23:59:59 GMT").isPresent());
    String later =
        DateTimeFormatter.ofPattern("EEE, dd MMM yyyy HH:mm:ss 'GMT'", Locale.US)
            .format(ZonedDateTime.now(ZoneOffset.UTC).plusSeconds(120));
    Duration wait = RetryAfter.retryAfterOf(later).orElseThrow();
    assertEquals(Duration.ofSeconds(wait.toSeconds()), wait);
  }

  @Test
  void impossibleHttpDatesGiveNoRetryAfter() {
    assertFalse(RetryAfter.retryAfterOf("Wed, 29 Feb 2015 07:28:00 GMT").isPresent());
    assertFalse(RetryAfter.retryAfterOf("Wed, 30 Feb 2016 07:28:00 GMT").isPresent());
    assertFalse(RetryAfter.retryAfterOf("Wed, 21 Oct 2015 23:59:60 GMT").isPresent());
    assertFalse(RetryAfter.retryAfterOf("Wed, 21 Oct 2015 07:60:00 GMT").isPresent());
    assertFalse(RetryAfter.retryAfterOf("Wed Oct  7 25:00:00 2015").isPresent());
    // A leap day that exists is a date, and it is in the past here.
    assertEquals(
        Duration.ZERO, RetryAfter.retryAfterOf("Tue, 29 Feb 2016 07:28:00 GMT").orElseThrow());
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
