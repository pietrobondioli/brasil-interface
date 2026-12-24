package br.com.brasilinterface.apis;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Arrays;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * The transport of the clients: one GET with its C-NET-3 retries, and the C-NET-6 no-redirect rule.
 *
 * <p>java.net.http resends a GET once by itself when the server closes the connection before it
 * sends any bytes. So a server that drops three connections is seen four times in Java, and the
 * shared case bcbSgs.getSeries.x011 is n/a for this package (tag library-resend).
 */
final class Http {
  static final String VERSION = "0.1.0";

  // Waits before the first and the second retry (C-NET-3).
  private static final List<Duration> WAITS = List.of(Duration.ofSeconds(1), Duration.ofSeconds(2));
  private static final List<Integer> RETRY_STATUS = List.of(502, 503, 504);
  // A longer timeout is capped here: it is still far beyond any real request.
  private static final Duration LONGEST = Duration.ofSeconds(Integer.MAX_VALUE);
  private static final int MAX_PORT = 65_535;
  // The scheme in ASCII letters (DEC-349). The host is a name or an IPv6 literal, with no user info
  // and no `%` (DEC-348). A port is 1 to 5 digits with no leading zero (DEC-350). The host is
  // checked by its characters, so an underscore passes here and is refused by clientOf.
  private static final Pattern BASE_URL =
      Pattern.compile(
          "(?i)(https?)://(\\[[0-9a-f:.]+]|[^/?#:@%\\[\\]]+)(?::([1-9][0-9]{0,4}))?(/[^?#]*)?");
  // A dot segment, written with a `.` or with `%2e` for each dot (DEC-348).
  private static final Pattern DOT_SEGMENT = Pattern.compile("(?:\\.|%2[eE]){1,2}");
  // The characters java.net.URI refuses, and a % not followed by two hex digits (DEC-348).
  private static final Pattern REFUSED =
      Pattern.compile("[\"<>\\\\^`{|}\\[\\]]|%(?![0-9A-Fa-f]{2})");

  /**
   * The one client of every call. Tests that need the default host replace it, one at a time (see
   * DefaultHostTest). It has no connect timeout: the deadline in {@link #request} covers the
   * connect.
   */
  static HttpClient transport =
      HttpClient.newBuilder()
          .version(HttpClient.Version.HTTP_1_1)
          .followRedirects(HttpClient.Redirect.NEVER)
          .build();

  private Http() {}

  /** Where and how one call sends its requests. {@code fn} is the spec id its errors carry. */
  record Client(String fn, String baseUrl, Duration timeout, String userAgent) {}

  /** A 2xx or 404 reply. */
  record Reply(int status, String text) {}

  /**
   * The status, the Retry-After header and the body; the body is null when it is over the limit.
   */
  record Raw(int status, @Nullable String retryAfter, @Nullable ByteBuffer body) {}

  /** The field and rule of a 400 the service sends for the caller's value (brasilApi.R2). */
  record Refusal(String field, String rule) {}

  /** Whether java.net.URI parses the root and finds a host, so java.net.http can send to it. */
  private static boolean sendable(String root) {
    try {
      return URI.create(wire(root)).getHost() != null;
    } catch (IllegalArgumentException e) {
      return false;
    }
  }

  /**
   * The client for a call, or {@code invalid_argument} for a timeout of 0 or less, a base URL that
   * is not an absolute http or https URL with a host, or a user agent that is not printable ASCII
   * with a visible character (C-NET-2).
   */
  static Client clientOf(String fn, String defaultUrl, @Nullable ClientOptions given) {
    ClientOptions options = given == null ? ClientOptions.builder().build() : given;
    Duration timeout = options.timeout();
    if (timeout.isNegative() || timeout.isZero()) {
      throw invalidArgument(fn, "timeout", "C-NET-2", fn + ": timeout must be above 0");
    }
    String root = options.baseUrl().orElse(defaultUrl).replaceFirst("/\\z", "");
    if (!within(root, '!', '~') || !absolute(root)) {
      throw invalidArgument(
          fn,
          "baseUrl",
          "C-NET-2",
          fn + ": baseUrl is not an absolute http or https URL with a host and no ? or #");
    }
    // java.net.http cannot send a host that java.net.URI does not parse, such as an underscore or a
    // bracketed host that is not IPv6 (DEC-350).
    if (!sendable(root)) {
      throw invalidArgument(
          fn,
          "baseUrl",
          "C-NET-2",
          fn + ": baseUrl host is one java.net.http cannot send, such as an underscore (DEC-350)");
    }
    String agent = options.userAgent();
    if (!within(agent, ' ', '~') || agent.isBlank()) {
      throw invalidArgument(
          fn,
          "userAgent",
          "C-NET-2",
          fn + ": userAgent is printable ASCII with a visible character");
    }
    return new Client(fn, root, timeout, agent);
  }

  /** Whether every character of the text is from {@code low} to {@code high}, both included. */
  private static boolean within(String text, char low, char high) {
    return text.chars().allMatch(c -> c >= low && c <= high);
  }

  /**
   * Whether the text is an absolute http or https URL with a host and no query, fragment or
   * backslash (C-NET-2), a port of 1 to 65535 when it has one, and no dot segment in its path
   * (DEC-348).
   */
  private static boolean absolute(String text) {
    Matcher m = BASE_URL.matcher(text);
    if (!m.matches() || text.indexOf('\\') >= 0) {
      return false;
    }
    if (m.group(4) != null
        && Arrays.stream(m.group(4).split("/"))
            .anyMatch(segment -> DOT_SEGMENT.matcher(segment).matches())) {
      return false;
    }
    // The digits are 1 to 5 and start above zero (DEC-350), so only the top of the range is
    // checked.
    return m.group(3) == null || Integer.parseInt(m.group(3)) <= MAX_PORT;
  }

  /**
   * The base URL as the request sends it: the characters java.net.URI refuses are percent-encoded
   * (DEC-348). An IPv6 literal keeps its brackets. The text is already checked by {@link
   * #clientOf}.
   */
  static String wire(String root) {
    Matcher m = BASE_URL.matcher(root);
    m.matches();
    String host = m.group(2);
    String port = m.group(3) == null ? "" : ":" + m.group(3);
    String path = m.group(4) == null ? "" : m.group(4);
    return m.group(1) + "://" + (host.startsWith("[") ? host : encode(host)) + port + encode(path);
  }

  private static String encode(String text) {
    return REFUSED
        .matcher(text)
        .replaceAll(r -> String.format("%%%02X", (int) r.group().charAt(0)));
  }

  static BrasilInterfaceApiException invalidArgument(
      String fn, String field, String rule, String message) {
    return new BrasilInterfaceApiException(
        ApiErrorKind.INVALID_ARGUMENT, fn, rule, message, Optional.of(field), Optional.empty());
  }

  static BrasilInterfaceApiException invalidInput(String fn, String rule, String message) {
    return new BrasilInterfaceApiException(
        ApiErrorKind.INVALID_INPUT, fn, rule, message, Optional.empty(), Optional.empty());
  }

  /** An {@code invalid_input} that names the argument it is about (cep.R9, cep.R13). */
  static BrasilInterfaceApiException invalidInput(
      String fn, String field, String rule, String message) {
    return new BrasilInterfaceApiException(
        ApiErrorKind.INVALID_INPUT, fn, rule, message, Optional.of(field), Optional.empty());
  }

  /** A 404 on a resource lookup, named by the rule that gives it. */
  static BrasilInterfaceApiException notFound(String fn, String rule) {
    return error(ApiErrorKind.NOT_FOUND, fn, rule, "HTTP 404");
  }

  /** A reply body outside the shape the rules give (C-ERR-2). */
  static BrasilInterfaceApiException mismatch(String fn) {
    return error(ApiErrorKind.UPSTREAM, fn, "C-ERR-2", "the reply has an unknown shape");
  }

  /** GET with the C-NET-3 retries. Gives a 2xx or 404 reply, and raises for anything else. */
  static Reply get(Client client, String path) {
    return get(client, path, null);
  }

  /**
   * As {@link #get(Client, String)}. A 400 raises {@code invalid_input} when the call gives a
   * refusal, and {@code upstream} otherwise.
   */
  static Reply get(Client client, String path, @Nullable Refusal refusal) {
    return attempt(client, path, refusal, 0);
  }

  private static Reply attempt(Client client, String path, @Nullable Refusal refusal, int attempt) {
    BrasilInterfaceApiException failure;
    try {
      Reply reply = request(client, path);
      if (reply.status() / 100 == 2 || reply.status() == 404) {
        return reply;
      }
      failure =
          reply.status() == 400 && refusal != null
              ? invalidInput(
                  client.fn(), refusal.field(), refusal.rule(), client.fn() + ": refused")
              : error(ApiErrorKind.UPSTREAM, client.fn(), "C-ERR-2", "HTTP " + reply.status());
      if (!RETRY_STATUS.contains(reply.status())) {
        throw failure;
      }
    } catch (BrasilInterfaceApiException e) {
      if (e.getKind() != ApiErrorKind.NETWORK && e.getKind() != ApiErrorKind.TIMEOUT) {
        throw e;
      }
      failure = e;
    }
    if (attempt >= WAITS.size()) {
      throw failure;
    }
    pause(WAITS.get(attempt), client.fn());
    return attempt(client, path, refusal, attempt + 1);
  }

  /** The JSON of a 2xx reply, or {@link Json#NONE}. A 404 raises {@code not_found}. */
  static Object getJson(Client client, String path) {
    return getJson(client, path, null);
  }

  /**
   * As {@link #getJson(Client, String)}, with the refusal of {@link #get(Client, String, Refusal)}.
   */
  static Object getJson(Client client, String path, @Nullable Refusal refusal) {
    return jsonOf(client, path, refusal, false, "C-ERR-2");
  }

  /**
   * As {@link #getJson(Client, String)}, but each number is read as its text
   * (Json.parseKeepingNumbers).
   */
  static Object getJsonKeepingNumbers(Client client, String path) {
    return getJsonKeepingNumbers(client, path, "C-ERR-2");
  }

  /**
   * As {@link #getJsonKeepingNumbers(Client, String)}, with a 404 named by {@code notFoundRule}.
   */
  static Object getJsonKeepingNumbers(Client client, String path, String notFoundRule) {
    return jsonOf(client, path, null, true, notFoundRule);
  }

  private static Object jsonOf(
      Client client,
      String path,
      @Nullable Refusal refusal,
      boolean keepNumbers,
      String notFoundRule) {
    Reply reply = get(client, path, refusal);
    if (reply.status() == 404) {
      throw notFound(client.fn(), notFoundRule);
    }
    return keepNumbers ? Json.parseKeepingNumbers(reply.text()) : Json.parseOrNone(reply.text());
  }

  /** The JSON of a 2xx reply, or empty for a 404 reply: the record gives none (C-NULL-1). */
  static Optional<Object> getJsonOr404(Client client, String path, @Nullable Refusal refusal) {
    Reply reply = get(client, path, refusal);
    return reply.status() == 404 ? Optional.empty() : Optional.of(Json.parseOrNone(reply.text()));
  }

  /** One request, with no retry. A 429 raises here; any other status comes back. */
  private static Reply request(Client client, String path) {
    String fn = client.fn();
    Duration limit = client.timeout().compareTo(LONGEST) > 0 ? LONGEST : client.timeout();
    HttpRequest request =
        HttpRequest.newBuilder(URI.create(wire(client.baseUrl()) + path))
            .header("accept", "application/json")
            .header("user-agent", client.userAgent())
            .GET()
            .build();
    // The deadline runs over the whole exchange, body included: the body handler completes last.
    CompletableFuture<HttpResponse<byte[]>> pending =
        transport.sendAsync(request, ReplyBody::handlerFor);
    try {
      HttpResponse<byte[]> response = pending.get(limit.toNanos(), TimeUnit.NANOSECONDS);
      // One Retry-After header is read. Two or more give no wait (DEC-343).
      List<String> retryAfter = response.headers().allValues("retry-after");
      return reply(
          fn,
          new Raw(
              response.statusCode(),
              retryAfter.size() == 1 ? retryAfter.get(0) : null,
              ReplyBody.wrapped(response.body())));
    } catch (TimeoutException e) {
      pending.cancel(true);
      throw error(ApiErrorKind.TIMEOUT, fn, "C-ERR-2", "timeout", e);
    } catch (ExecutionException e) {
      throw error(ApiErrorKind.NETWORK, fn, "C-ERR-2", "network", e);
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
      throw error(ApiErrorKind.NETWORK, fn, "C-ERR-2", "interrupted", e);
    }
  }

  /**
   * The reply, or the error a 429, an over-size body or a body that is not UTF-8 gives (C-ERR-2).
   */
  private static Reply reply(String fn, Raw raw) {
    if (raw.status() == 429) {
      Optional<Duration> retryAfter =
          RetryAfter.retryAfterOf(raw.retryAfter() == null ? "" : raw.retryAfter());
      throw new BrasilInterfaceApiException(
          ApiErrorKind.RATE_LIMITED,
          fn,
          "C-ERR-2",
          fn + ": HTTP 429",
          Optional.empty(),
          retryAfter);
    }
    if (!ReplyBody.readsBody(raw.status())) {
      return new Reply(raw.status(), "");
    }
    ByteBuffer body = raw.body();
    if (body == null) {
      throw error(ApiErrorKind.UPSTREAM, fn, "C-ERR-2", "reply body is over 32 MiB");
    }
    try {
      String text = StandardCharsets.UTF_8.newDecoder().decode(body).toString();
      return new Reply(raw.status(), text);
    } catch (CharacterCodingException e) {
      throw error(ApiErrorKind.UPSTREAM, fn, "C-ERR-2", "reply body is not UTF-8", e);
    }
  }

  private static void pause(Duration wait, String fn) {
    try {
      Thread.sleep(wait.toMillis());
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
      throw error(ApiErrorKind.NETWORK, fn, "C-ERR-2", "interrupted", e);
    }
  }

  private static BrasilInterfaceApiException error(
      ApiErrorKind kind, String fn, String rule, String detail) {
    return new BrasilInterfaceApiException(
        kind, fn, rule, fn + ": " + detail, Optional.empty(), Optional.empty());
  }

  private static BrasilInterfaceApiException error(
      ApiErrorKind kind, String fn, String rule, String detail, Exception cause) {
    return new BrasilInterfaceApiException(kind, fn, rule, fn + ": " + detail, cause);
  }
}
