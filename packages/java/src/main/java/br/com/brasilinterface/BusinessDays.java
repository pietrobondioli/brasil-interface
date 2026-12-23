package br.com.brasilinterface;

import java.time.DayOfWeek;
import java.time.LocalDate;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * The business days of one scope (date.R17). Each year's holidays are read once per call, when the
 * walk first reaches that year (DEC-261).
 */
final class BusinessDays {
  private final List<BrDate.HolidayRow> rows;
  private final Map<Integer, Set<Long>> holidays = new HashMap<>();

  BusinessDays(List<BrDate.HolidayRow> rows) {
    this.rows = rows;
  }

  /** Monday to Friday, and not a holiday of the scope. */
  boolean isBusiness(long day) {
    LocalDate date = LocalDate.ofEpochDay(day);
    DayOfWeek weekday = date.getDayOfWeek();
    if (weekday == DayOfWeek.SATURDAY || weekday == DayOfWeek.SUNDAY) {
      return false;
    }
    return !holidays.computeIfAbsent(date.getYear(), this::holidaysOf).contains(day);
  }

  private Set<Long> holidaysOf(int year) {
    return rows.stream()
        .flatMapToLong(row -> BrDate.dayOf(row, year).stream())
        .boxed()
        .collect(Collectors.toSet());
  }
}
