package br.com.brasilinterface;

import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.OptionalLong;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * ISO dates as calendar days: whole numbers counted from 1970-01-01, with no time zone (C-SIG-10).
 */
final class IsoDate {
  private static final Pattern ISO = Pattern.compile("[0-9]{4}-[0-9]{2}-[0-9]{2}");
  private static final long FIRST = LocalDate.of(1, 1, 1).toEpochDay();
  private static final long LAST = LocalDate.of(9999, 12, 31).toEpochDay();

  private IsoDate() {}

  /** The day of an ISO date of a real day in years 0001 to 9999, or empty (C-SIG-10). */
  static OptionalLong parseDay(@Nullable String value) {
    if (value == null || !ISO.matcher(value).matches()) {
      return OptionalLong.empty();
    }
    try {
      LocalDate date = LocalDate.parse(value);
      return date.getYear() >= 1 ? OptionalLong.of(date.toEpochDay()) : OptionalLong.empty();
    } catch (DateTimeParseException e) {
      return OptionalLong.empty();
    }
  }

  /** The ISO date of a day in years 0001 to 9999. */
  static String isoDate(long day) {
    return LocalDate.ofEpochDay(day).toString();
  }

  /** Whether a day has an ISO date. */
  static boolean inRange(long day) {
    return day >= FIRST && day <= LAST;
  }
}
