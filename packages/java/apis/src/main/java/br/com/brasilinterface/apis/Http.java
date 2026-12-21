package br.com.brasilinterface.apis;

import java.net.URI;
import java.net.URISyntaxException;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.time.Instant;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.regex.Pattern;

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
  private static final Pattern SECONDS = Pattern.compile("[0-9]+");
  private static final Pattern HTTP_DATE =
      Pattern.compile(
          "[A-Z][a-z]{2}, [0-9]{2} [A-Z][a-z]{2} [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT");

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
   * The client for a call, or {@code invalid_argument} for a timeout of 0 or less, a base URL that
   * is not an absolute http or https URL with a host, or a user agent that is not printable ASCII
   * with a visible character (C-NET-2).
   */
  static Client clientOf(String fn, String defaultUrl, ClientOptions options) {
    Duration timeout = options.timeout();
    if (timeout.isNegative() || timeout.isZero()) {
      throw invalidArgument(fn, fn + ": timeout must be above 0");
    }
    String root = options.baseUrl().orElse(defaultUrl).replaceFirst("/\\z", "");
    if (!within(root, '!', '~') || !absolute(root)) {
      throw invalidArgument(fn, fn + ": baseUrl is not an absolute http or https URL with a host");
    }
    String agent = options.userAgent();
    if (!within(agent, ' ', '~') || agent.isBlank()) {
      throw invalidArgument(fn, fn + ": userAgent is printable ASCII with a visible character");
    }
    return new Client(fn, root, timeout, agent);
  }

  /** Whether every character of the text is from {@code low} to {@code high}, both included. */
  private static boolean within(String text, char low, char high) {
    return text.chars().allMatch(c -> c >= low && c <= high);
  }

  /** Whether the text is an absolute http or https URL with a host (C-NET-2). */
  private static boolean absolute(String text) {
    try {
      URI uri = new URI(text);
      String scheme = String.valueOf(uri.getScheme()).toLowerCase(Locale.ROOT);
      return uri.isAbsolute()
          && uri.getHost() != null
          && uri.getPort() != 0
          && uri.getPort() <= MAX_PORT
          && ("http".equals(scheme) || "https".equals(scheme));
    } catch (URISyntaxException e) {
      return false;
    }
  }

  static BrasilInterfaceApiException invalidArgument(String fn, String message) {
    return new BrasilInterfaceApiException(
        ApiErrorKind.INVALID_ARGUMENT, fn, message, Optional.empty());
  }

  static BrasilInterfaceApiException invalidInput(String fn, String message) {
    return new BrasilInterfaceApiException(
        ApiErrorKind.INVALID_INPUT, fn, message, Optional.empty());
  }

  /** A 404 on a resource lookup (C-ERR-2). */
  static BrasilInterfaceApiException notFound(String fn) {
    return error(ApiErrorKind.NOT_FOUND, fn, "HTTP 404");
  }

  /** A reply body outside the shape the rules give. */
  static BrasilInterfaceApiException mismatch(String fn) {
    return error(ApiErrorKind.UPSTREAM, fn, "the reply has an unknown shape");
  }

  /** GET with the C-NET-3 retries. Gives a 2xx or 404 reply, and raises for anything else. */
  static Reply get(Client client, String path) {
    return get(client, path, 0);
  }

  private static Reply get(Client client, String path, int attempt) {
    BrasilInterfaceApiException failure;
    try {
      Reply reply = request(client, path);
      if (reply.status() / 100 == 2 || reply.status() == 404) {
        return reply;
      }
      failure = error(ApiErrorKind.UPSTREAM, client.fn(), "HTTP " + reply.status());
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
    return get(client, path, attempt + 1);
  }

  /** The JSON of a 2xx reply, or {@link Json#NONE}. A 404 raises {@code not_found}. */
  static Object getJson(Client client, String path) {
    Reply reply = get(client, path);
    if (reply.status() == 404) {
      throw notFound(client.fn());
    }
    return Json.parseOrNone(reply.text());
  }

  /** One request, with no retry. A 429 raises here; any other status comes back. */
  private static Reply request(Client client, String path) {
    String fn = client.fn();
    Duration limit = client.timeout().compareTo(LONGEST) > 0 ? LONGEST : client.timeout();
    HttpRequest request =
        HttpRequest.newBuilder(URI.create(client.baseUrl() + path))
            .header("accept", "application/json")
            .header("user-agent", client.userAgent())
            .GET()
            .build();
    // The deadline runs over the whole exchange, body included: the body handler completes last.
    CompletableFuture<HttpResponse<String>> pending =
        transport.sendAsync(request, HttpResponse.BodyHandlers.ofString());
    try {
      return reply(fn, pending.get(limit.toNanos(), TimeUnit.NANOSECONDS));
    } catch (TimeoutException e) {
      pending.cancel(true);
      throw error(ApiErrorKind.TIMEOUT, fn, "timeout", e);
    } catch (ExecutionException e) {
      throw error(ApiErrorKind.NETWORK, fn, "network", e);
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
      throw error(ApiErrorKind.NETWORK, fn, "interrupted", e);
    }
  }

  private static Reply reply(String fn, HttpResponse<String> response) {
    if (response.statusCode() == 429) {
      Optional<Duration> retryAfter =
          retryAfterOf(response.headers().firstValue("retry-after").orElse(""));
      throw new BrasilInterfaceApiException(
          ApiErrorKind.RATE_LIMITED, fn, fn + ": HTTP 429", retryAfter);
    }
    return new Reply(response.statusCode(), response.body());
  }

  /**
   * The time a {@code Retry-After} header asks for, or empty for one in neither of its two forms.
   */
  static Optional<Duration> retryAfterOf(String header) {
    if (SECONDS.matcher(header).matches()) {
      try {
        return Optional.of(Duration.ofSeconds(Long.parseLong(header)));
      } catch (NumberFormatException e) {
        return Optional.empty();
      }
    }
    if (!HTTP_DATE.matcher(header).matches()) {
      return Optional.empty();
    }
    try {
      Instant when = ZonedDateTime.parse(header, DateTimeFormatter.RFC_1123_DATE_TIME).toInstant();
      Duration left = Duration.between(Instant.now(), when);
      return Optional.of(left.isNegative() ? Duration.ZERO : left);
    } catch (DateTimeParseException e) {
      return Optional.empty();
    }
  }

  private static void pause(Duration wait, String fn) {
    try {
      Thread.sleep(wait.toMillis());
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
      throw error(ApiErrorKind.NETWORK, fn, "interrupted", e);
    }
  }

  private static BrasilInterfaceApiException error(ApiErrorKind kind, String fn, String detail) {
    return new BrasilInterfaceApiException(kind, fn, fn + ": " + detail, Optional.empty());
  }

  private static BrasilInterfaceApiException error(
      ApiErrorKind kind, String fn, String detail, Exception cause) {
    return new BrasilInterfaceApiException(kind, fn, fn + ": " + detail, cause);
  }
}
