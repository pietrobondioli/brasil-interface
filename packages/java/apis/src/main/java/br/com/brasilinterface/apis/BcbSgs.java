package br.com.brasilinterface.apis;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** The Banco Central SGS series, read through its REST API (spec domain {@code bcbSgs}). */
public final class BcbSgs {
  private static final String FN = "bcbSgs.getSeries";
  private static final String SELIC_FN = "bcbSgs.selic";
  private static final long SELIC_CODE = 11;
  private static final String BASE = "https://api.bcb.gov.br";
  private static final long MAX_CODE = (1L << 53) - 1;
  private static final Pattern ISO = Pattern.compile("[0-9]{4}-[0-9]{2}-[0-9]{2}");
  private static final Pattern REPLY_DATE = Pattern.compile("([0-9]{2})/([0-9]{2})/([0-9]{4})");
  private static final Pattern DECIMAL = Pattern.compile("-?[0-9]+(?:\\.[0-9]+)?");
  private static final DateTimeFormatter DMY =
      DateTimeFormatter.ofPattern("dd/MM/uuuu", Locale.ROOT);

  private BcbSgs() {}

  /** One value of a series: the ISO date, and the value as the API wrote it. */
  public record SeriesPoint(String date, String value) {}

  /**
   * The points of a series from {@code startDate} to {@code endDate}, both included, in date order.
   */
  public static List<SeriesPoint> getSeries(
      long code, @Nullable String startDate, @Nullable String endDate) {
    return getSeries(code, startDate, endDate, ClientOptions.builder().build());
  }

  /** As {@link #getSeries(long, String, String)}, with the client options. */
  public static List<SeriesPoint> getSeries(
      long code, @Nullable String startDate, @Nullable String endDate, ClientOptions options) {
    return series(FN, code, startDate, endDate, options);
  }

  /**
   * The daily Selic rate (% a.d.) from {@code startDate} to {@code endDate}, both included, in date
   * order: series 11 (bcbSgs.R11).
   */
  public static List<SeriesPoint> selic(@Nullable String startDate, @Nullable String endDate) {
    return selic(startDate, endDate, ClientOptions.builder().build());
  }

  /** As {@link #selic(String, String)}, with the client options. */
  public static List<SeriesPoint> selic(
      @Nullable String startDate, @Nullable String endDate, ClientOptions options) {
    return series(SELIC_FN, SELIC_CODE, startDate, endDate, options);
  }

  /**
   * The monthly IPCA change (% a month) from {@code startDate} to {@code endDate}, both included,
   * in date order: series 433 (bcbSgs.R12).
   */
  public static List<SeriesPoint> ipca(@Nullable String startDate, @Nullable String endDate) {
    return ipca(startDate, endDate, ClientOptions.builder().build());
  }

  /** As {@link #ipca(String, String)}, with the client options. */
  public static List<SeriesPoint> ipca(
      @Nullable String startDate, @Nullable String endDate, ClientOptions options) {
    return series("bcbSgs.ipca", 433, startDate, endDate, options);
  }

  /**
   * The daily CDI rate (% a.d.) from {@code startDate} to {@code endDate}, both included, in date
   * order: series 12 (bcbSgs.R13).
   */
  public static List<SeriesPoint> cdi(@Nullable String startDate, @Nullable String endDate) {
    return cdi(startDate, endDate, ClientOptions.builder().build());
  }

  /** As {@link #cdi(String, String)}, with the client options. */
  public static List<SeriesPoint> cdi(
      @Nullable String startDate, @Nullable String endDate, ClientOptions options) {
    return series("bcbSgs.cdi", 12, startDate, endDate, options);
  }

  /** The points of a series; {@code fn} is the spec id the errors name (getSeries or selic). */
  private static List<SeriesPoint> series(
      String fn,
      long code,
      @Nullable String startDate,
      @Nullable String endDate,
      ClientOptions options) {
    Http.Client client = Http.clientOf(fn, BASE, options);
    if (code < 1 || code > MAX_CODE) {
      throw Http.invalidArgument(fn, "code", "bcbSgs.R1", fn + ": code must be 1 to 2^53 - 1");
    }
    LocalDate start = isoDay(fn, startDate);
    LocalDate end = isoDay(fn, endDate);
    if (start.isAfter(end)) {
      throw Http.invalidArgument(fn, "startDate", "bcbSgs.R2", fn + ": startDate is after endDate");
    }
    List<SeriesPoint> points = new ArrayList<>();
    LocalDate from = start;
    while (!from.isAfter(end)) {
      LocalDate to = windowEnd(from, end);
      points.addAll(windowPoints(client, code, from, to));
      from = to.plusDays(1);
    }
    return points.stream().sorted(Comparator.comparing(SeriesPoint::date)).toList();
  }

  /**
   * The day of an ISO date, or {@code invalid_input} when it is not the date of a real day
   * (C-SIG-10).
   */
  private static LocalDate isoDay(String fn, @Nullable String value) {
    return dayOf(value)
        .orElseThrow(() -> Http.invalidInput(fn, "bcbSgs.R2", fn + ": not an ISO date: " + value));
  }

  /** The day of an ISO date in years 0001 to 9999, or empty when it is not a real day. */
  static Optional<LocalDate> dayOf(@Nullable String value) {
    if (value == null || !ISO.matcher(value).matches()) {
      return Optional.empty();
    }
    try {
      LocalDate day = LocalDate.parse(value);
      return day.getYear() >= 1 ? Optional.of(day) : Optional.empty();
    } catch (DateTimeParseException e) {
      return Optional.empty();
    }
  }

  /**
   * The last day of the window that starts at {@code from}: ten years on, less a day, or {@code
   * end}.
   */
  private static LocalDate windowEnd(LocalDate from, LocalDate end) {
    LocalDate last = from.plusYears(10).minusDays(1);
    if (from.getMonthValue() == 2 && from.getDayOfMonth() == 29) {
      // A leap day ten years on is 28 February; the window runs to it, not to the day before.
      last = last.plusDays(1);
    }
    return last.isBefore(end) ? last : end;
  }

  /** The points of one window. A 404 with an {@code erro} object means there are none (R6, R7). */
  private static List<SeriesPoint> windowPoints(
      Http.Client client, long code, LocalDate from, LocalDate to) {
    String path =
        "/dados/serie/bcdata.sgs."
            + code
            + "/dados?formato=json&dataInicial="
            + DMY.format(from)
            + "&dataFinal="
            + DMY.format(to);
    Http.Reply reply = Http.get(client, path);
    Object body = Json.parseOrNone(reply.text());
    if (reply.status() == 404) {
      if (body instanceof Map<?, ?> map && map.get("erro") instanceof Map<?, ?>) {
        return List.of();
      }
      throw Http.notFound(client.fn(), "bcbSgs.R7");
    }
    if (!(body instanceof List<?> items)) {
      throw Http.mismatch(client.fn());
    }
    List<SeriesPoint> points = new ArrayList<>();
    for (Object item : items) {
      points.add(pointOf(client.fn(), item));
    }
    return points;
  }

  /** One object of a reply (R5): {@code data} as dd/MM/yyyy, {@code valor} as decimal text. */
  private static SeriesPoint pointOf(String fn, Object raw) {
    Item item = new Item(fn, raw);
    Matcher day = REPLY_DATE.matcher(item.text("data"));
    String value = item.text("valor");
    if (!day.matches() || !DECIMAL.matcher(value).matches()) {
      throw Http.mismatch(fn);
    }
    String date = day.group(3) + "-" + day.group(2) + "-" + day.group(1);
    if (dayOf(date).isEmpty()) {
      throw Http.mismatch(fn);
    }
    return new SeriesPoint(date, value);
  }
}
