package br.com.brasilinterface.apis;

import java.time.DateTimeException;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Optional;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** The Retry-After header (C-NET-3): a count of seconds, or one of the three HTTP-date forms. */
final class RetryAfter {
  private RetryAfter() {}

  // The longest wait a Retry-After gives, in whole seconds (DEC-343).
  private static final long MAX_WAIT = Integer.MAX_VALUE;
  private static final Pattern SECONDS = Pattern.compile("[0-9]+");
  // The lookbehind keeps a long run inside the text linear.
  private static final Pattern SPACES_AROUND = Pattern.compile("^[ \\t]+|(?<![ \\t])[ \\t]+$");
  // The three forms of RFC 9110, section 5.6.7. The weekday is one of the seven names (DEC-344).
  private static final String SHORT_DAY = "(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)";
  private static final String LONG_DAY =
      "(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)";
  private static final List<Pattern> HTTP_DATES =
      List.of(
          Pattern.compile(
              SHORT_DAY
                  + ", (?<day>[0-9]{2}) (?<month>[A-Z][a-z]{2}) (?<year>[0-9]{4})"
                  + " (?<time>[0-9:]{8}) GMT"),
          Pattern.compile(
              LONG_DAY
                  + ", (?<day>[0-9]{2})-(?<month>[A-Z][a-z]{2})-(?<year>[0-9]{2})"
                  + " (?<time>[0-9:]{8}) GMT"),
          Pattern.compile(
              SHORT_DAY
                  + " (?<month>[A-Z][a-z]{2}) (?<day>[ 0-9][0-9]) (?<time>[0-9:]{8})"
                  + " (?<year>[0-9]{4})"));
  // Fixed names: a locale never changes which month a name is.
  private static final List<String> MONTHS =
      List.of("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec");

  /**
   * The time a {@code Retry-After} header asks for, or empty for one in neither of its two forms
   * (C-NET-3). Spaces and tabs around the value do not count.
   */
  static Optional<Duration> retryAfterOf(String header) {
    return retryAfterOf(header, Instant.now());
  }

  /** As {@link #retryAfterOf(String)}, for a date counted from {@code now} (the tests fix it). */
  static Optional<Duration> retryAfterOf(String header, Instant now) {
    String text = SPACES_AROUND.matcher(header).replaceAll("");
    if (SECONDS.matcher(text).matches()) {
      try {
        return waitOf(Long.parseLong(text));
      } catch (NumberFormatException e) {
        // More digits than a long holds: above the cap.
        return Optional.empty();
      }
    }
    Optional<Instant> when = httpDate(text);
    if (when.isEmpty()) {
      return Optional.empty();
    }
    // A wait is rounded up to a whole second (C-NET-3): 29.3 s gives 30.
    Duration wait = Duration.between(now, when.get());
    return waitOf(wait.getSeconds() + (wait.getNano() > 0 ? 1 : 0));
  }

  /** A wait in whole seconds: a past time is 0, and a wait above the cap gives none (DEC-343). */
  private static Optional<Duration> waitOf(long seconds) {
    if (seconds < 0) {
      return Optional.of(Duration.ZERO);
    }
    return seconds > MAX_WAIT ? Optional.empty() : Optional.of(Duration.ofSeconds(seconds));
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

  /**
   * The UTC instant of a matched HTTP date, or empty when the date or the time does not exist, or
   * the year is 0000 (C-NET-3).
   */
  private static Optional<Instant> instantOf(Matcher m) {
    String year = m.group("year");
    int month = MONTHS.indexOf(m.group("month")) + 1;
    try {
      LocalDate date =
          LocalDate.of(
              year.length() == 2 ? fullYear(year) : Integer.parseInt(year),
              month,
              Integer.parseInt(m.group("day").trim()));
      if (date.getYear() < 1) {
        return Optional.empty();
      }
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
}
