package br.com.brasilinterface.apis;

import java.net.URI;
import java.net.URISyntaxException;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.DateTimeException;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Locale;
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
  private static final Pattern SECONDS = Pattern.compile("[0-9]+");
  // The lookbehind keeps a long run inside the text linear.
  private static final Pattern SPACES_AROUND = Pattern.compile("^[ \\t]+|(?<![ \\t])[ \\t]+$");
  // The three forms of RFC 9110, section 5.6.7. The weekday is not checked.
  private static final List<Pattern> HTTP_DATES =
      List.of(
          Pattern.compile(
              "[A-Z][a-z]{2}, (?<day>[0-9]{2}) (?<month>[A-Z][a-z]{2}) (?<year>[0-9]{4})"
                  + " (?<time>[0-9:]{8}) GMT"),
          Pattern.compile(
              "[A-Z][a-z]{5,8}, (?<day>[0-9]{2})-(?<month>[A-Z][a-z]{2})-(?<year>[0-9]{2})"
                  + " (?<time>[0-9:]{8}) GMT"),
          Pattern.compile(
              "[A-Z][a-z]{2} (?<month>[A-Z][a-z]{2}) (?<day>[ 0-9][0-9]) (?<time>[0-9:]{8})"
                  + " (?<year>[0-9]{4})"));
  // Fixed names: a locale never changes which month a name is.
  private static final List<String> MONTHS =
      List.of("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec");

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

  /** The field and rule of a 400 the service sends for the caller's value (brasilApi.R2). */
  record Refusal(String field, String rule) {}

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
   * Whether the text is an absolute http or https URL with a host and no query or fragment
   * (C-NET-2). A bare {@code ?} gives an empty raw query, not null.
   */
  private static boolean absolute(String text) {
    try {
      URI uri = new URI(text);
      String scheme = String.valueOf(uri.getScheme()).toLowerCase(Locale.ROOT);
      return uri.isAbsolute()
          && uri.getHost() != null
          && uri.getRawQuery() == null
          && uri.getRawFragment() == null
          && uri.getPort() != 0
          && uri.getPort() <= MAX_PORT
          && ("http".equals(scheme) || "https".equals(scheme));
    } catch (URISyntaxException e) {
      return false;
    }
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
   * As {@link #getJson(Client, String)}, but each number is read as its text (Json.numbersAsText).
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
    return Json.parseOrNone(keepNumbers ? Json.numbersAsText(reply.text()) : reply.text());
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
      throw error(ApiErrorKind.TIMEOUT, fn, "C-ERR-2", "timeout", e);
    } catch (ExecutionException e) {
      throw error(ApiErrorKind.NETWORK, fn, "C-ERR-2", "network", e);
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
      throw error(ApiErrorKind.NETWORK, fn, "C-ERR-2", "interrupted", e);
    }
  }

  private static Reply reply(String fn, HttpResponse<String> response) {
    if (response.statusCode() == 429) {
      Optional<Duration> retryAfter =
          retryAfterOf(response.headers().firstValue("retry-after").orElse(""));
      throw new BrasilInterfaceApiException(
          ApiErrorKind.RATE_LIMITED,
          fn,
          "C-ERR-2",
          fn + ": HTTP 429",
          Optional.empty(),
          retryAfter);
    }
    return new Reply(response.statusCode(), response.body());
  }

  /**
   * The time a {@code Retry-After} header asks for, or empty for one in neither of its two forms
   * (C-NET-3). Spaces and tabs around the value do not count.
   */
  static Optional<Duration> retryAfterOf(String header) {
    String text = SPACES_AROUND.matcher(header).replaceAll("");
    if (SECONDS.matcher(text).matches()) {
      try {
        return Optional.of(Duration.ofSeconds(Long.parseLong(text)));
      } catch (NumberFormatException e) {
        return Optional.empty();
      }
    }
    Optional<Instant> when = httpDate(text);
    if (when.isEmpty()) {
      return Optional.empty();
    }
    Duration left = Duration.between(Instant.now(), when.get());
    return Optional.of(left.isNegative() ? Duration.ZERO : left);
  }

  /** The instant of an HTTP date in one of its three forms, or empty for anything else. */
  private static Optional<Instant> httpDate(String text) {
    for (Pattern form : HTTP_DATES) {
      Matcher m = form.matcher(text);
      if (m.matches()) {
        return instantOf(m);
      }
    }
    return Optional.empty();
  }

  /** The UTC instant of a matched HTTP date, or empty when the date or the time does not exist. */
  private static Optional<Instant> instantOf(Matcher m) {
    String year = m.group("year");
    int month = MONTHS.indexOf(m.group("month")) + 1;
    try {
      LocalDate date =
          LocalDate.of(
              year.length() == 2 ? fullYear(year) : Integer.parseInt(year),
              month,
              Integer.parseInt(m.group("day").trim()));
      LocalTime time = LocalTime.parse(m.group("time"));
      return Optional.of(LocalDateTime.of(date, time).toInstant(ZoneOffset.UTC));
    } catch (DateTimeException e) {
      return Optional.empty();
    }
  }

  /**
   * A two-digit year is in this century, or in the last one when that would be over 50 years ahead
   * (C-NET-3).
   */
  private static int fullYear(String yy) {
    int now = LocalDate.now(ZoneOffset.UTC).getYear();
    int near = now - now % 100 + Integer.parseInt(yy);
    return near > now + 50 ? near - 100 : near;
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
