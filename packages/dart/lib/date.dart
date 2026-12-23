/// Date: the national and UF holidays of a date or a year. Dates are ISO
/// strings (`YYYY-MM-DD`, C-SIG-10); a holiday row is in force between its
/// validity dates.
///
/// Import with a prefix:
/// `import 'package:brasil_interface/date.dart' as date;`
library;

import 'package:brasil_interface/number.dart' as number;
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/date_data.dart';
import 'package:brasil_interface/src/iso_date.dart';
import 'package:brasil_interface/src/uf.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// One holiday on one day, in one scope (`BR` or a UF).
final class Holiday {
  /// Creates one holiday.
  const new({required this.date, required this.name, required this.scope});

  /// The ISO date of the holiday.
  final String date;

  /// The name of the holiday, as the law gives it.
  final String name;

  /// `BR` for national holidays, else the UF.
  final String scope;

  @override
  String toString() => 'Holiday(date: $date, name: $name, scope: $scope)';
}

/// Easter Sunday of [year], as a day (date.R11, Meeus, Jones and Butcher).
int _easter(int year) {
  final a = year % 19;
  final b = year ~/ 100;
  final c = year % 100;
  final g = (b - (b + 8) ~/ 25 + 1) ~/ 3;
  final h = (19 * a + b - b ~/ 4 - g + 15) % 30;
  final l = (32 + 2 * (b % 4) + 2 * (c ~/ 4) - h - (c % 4)) % 7;
  final m = (a + 11 * h + 22 * l) ~/ 451;
  final n = h + l - 7 * m + 114;
  return dayFrom(year, n ~/ 31, n % 31 + 1);
}

/// The day a holiday rule gives in [year]: `MM-DD`, `easter+n`, `easter-n`, or
/// `date.R13` for SC (25 November moves to the next Sunday on a weekday).
int _dayOfRule(String rule, int year) {
  if (rule.startsWith('easter')) {
    return _easter(year) + int.parse(rule.substring('easter'.length));
  }
  if (rule == 'date.R13') {
    final day = dayFrom(year, 11, 25);
    final w = weekday(day);
    return w == 0 || w == 6 ? day : day + 7 - w;
  }
  return dayFrom(
    year,
    int.parse(rule.substring(0, 2)),
    int.parse(rule.substring(3)),
  );
}

/// The ISO date of a holiday row in [year], or null when its law is not in
/// force on that date (date.R5, R14).
String? _dateOf(String rule, String? validFrom, String? validUntil, int year) {
  final date = isoDate(_dayOfRule(rule, year));
  final from = validFrom ?? date;
  final until = validUntil ?? date;
  return from.compareTo(date) <= 0 && date.compareTo(until) <= 0 ? date : null;
}

/// The holiday rows of [uf] (or national only when null). Throws `unsupported`
/// when a row of that scope is on hold (date.R7).
List<(String, String, String?, String?, String?)> _rowsFor(
  String fn,
  String? uf,
) {
  final scope = uf == null ? 'BR' : ufOf(fn, uf);
  final rows = <(String, String, String?, String?, String?)>[];
  var onHold = false;
  for (final (rowUf, rule, from, until, answer, name) in dateHolidays) {
    if (rowUf != 'BR' && rowUf != scope) continue;
    if (answer == 'unsupported') onHold = true;
    if (answer == 'holiday') rows.add((rule, rowUf, from, until, name));
  }
  if (onHold) {
    throw BrasilInterfaceException(
      ErrorKind.unsupported,
      fn,
      '$fn: the holidays of $scope are on hold',
      rule: 'date.R7',
    );
  }
  return rows;
}

/// Whether [value] is a holiday in [uf] (national when null). `false` for a
/// bad date (C-SIG-1). Throws `invalid_argument` or `unsupported` for [uf].
bool isHoliday(String value, {String? uf}) {
  final rows = _rowsFor('date.isHoliday', uf);
  final day = parseDay(value);
  if (day == null) return false;
  final year = int.parse(value.substring(0, 4));
  final iso = isoDate(day);
  return rows.any((r) => _dateOf(r.$1, r.$3, r.$4, year) == iso);
}

/// The holidays of [year] in [uf] (national when null), sorted by date, then
/// scope, then name (R15). Throws `invalid_argument` for a year outside 1 to
/// 9999.
List<Holiday> getHolidays(int year, {String? uf}) {
  const fn = 'date.getHolidays';
  final rows = _rowsFor(fn, uf);
  if (year < 1 || year > 9999) {
    throw badArgument(fn, 'year', 'date.R16', 'year must be 1 to 9999');
  }
  final found = <Holiday>[];
  for (final (rule, scope, from, until, name) in rows) {
    final date = _dateOf(rule, from, until, year);
    if (date != null) {
      found.add(Holiday(date: date, name: name!, scope: scope));
    }
  }
  found.sort((a, b) {
    final byDate = a.date.compareTo(b.date);
    if (byDate != 0) return byDate;
    final byScope = a.scope.compareTo(b.scope);
    return byScope != 0 ? byScope : a.name.compareTo(b.name);
  });
  return found;
}

/// The business-day test of one scope (date.R17). Options are read here, so
/// [fn] and [uf] must be checked before any argument. A year's holidays are
/// read once, when a walk first reaches that year (DEC-261).
bool Function(int) _businessDays(String fn, String? uf) {
  final rows = _rowsFor(fn, uf);
  final years = <int, Set<String>>{};
  return (int day) {
    final w = weekday(day);
    if (w == 0 || w == 6) return false;
    final iso = isoDate(day);
    final year = int.parse(iso.substring(0, 4));
    final holidays = years.putIfAbsent(
      year,
      () => {for (final r in rows) ?_dateOf(r.$1, r.$3, r.$4, year)},
    );
    return !holidays.contains(iso);
  };
}

BrasilInterfaceException _outOfRange(String fn, String rule) =>
    BrasilInterfaceException(
      ErrorKind.outOfRange,
      fn,
      '$fn: the result is outside 0001-01-01 to 9999-12-31',
      rule: rule,
    );

/// Walks [n] business days from [date], forward for [step] 1 and back for -1
/// (date.R18, date.R19). Options are read first, then n, then the date
/// (C-SIG-12).
String _walk(String fn, String date, int n, String? uf, int step) {
  final rule = step > 0 ? 'date.R18' : 'date.R19';
  final business = _businessDays(fn, uf);
  if (n < 0) {
    throw badArgument(fn, 'n', rule, 'n must be a whole number, 0 or more');
  }
  final day = parseDay(date);
  if (day == null) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: the date is not a real day',
      rule: 'date.R2',
    );
  }
  // Each business day is at least one day away, so more days than are left can
  // never be reached (DEC-261).
  final room = step > 0 ? dayFrom(9999, 12, 31) - day : day - dayFrom(1, 1, 1);
  if (n > room) throw _outOfRange(fn, rule);
  var cur = day;
  var found = 0;
  while (found < n) {
    cur += step;
    if (!inRange(cur)) throw _outOfRange(fn, rule);
    if (business(cur)) found++;
  }
  return isoDate(cur);
}

/// Whether [value] is a business day: Monday to Friday, and not a holiday of
/// the scope (date.R17). `false` for a value that is not a real date (DEC-260).
/// Throws for [uf] as [isHoliday] does.
bool isBusinessDay(String value, {String? uf}) {
  final business = _businessDays('date.isBusinessDay', uf);
  final day = parseDay(value);
  return day != null && business(day);
}

/// The n-th business day after [date]. With n = 0 it returns [date] (date.R18).
String addBusinessDays(String date, int n, {String? uf}) =>
    _walk('date.addBusinessDays', date, n, uf, 1);

/// The n-th business day before [date]. With n = 0 it returns [date]
/// (date.R19).
String subBusinessDays(String date, int n, {String? uf}) =>
    _walk('date.subBusinessDays', date, n, uf, -1);

/// The business days d with [startDate] < d <= [endDate]. Negative when
/// [endDate] is before [startDate] (date.R20).
int differenceInBusinessDays(String startDate, String endDate, {String? uf}) {
  const fn = 'date.differenceInBusinessDays';
  final business = _businessDays(fn, uf);
  final start = parseDay(startDate);
  final end = parseDay(endDate);
  if (start == null || end == null) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      'date.differenceInBusinessDays: a date is not a real day',
      rule: 'date.R2',
    );
  }
  final forward = start <= end;
  final lo = forward ? start : end;
  final hi = forward ? end : start;
  var count = 0;
  for (var day = lo + 1; day <= hi; day++) {
    if (business(day)) count++;
  }
  return forward ? count : -count;
}

const _months = [
  'janeiro',
  'fevereiro',
  'março',
  'abril',
  'maio',
  'junho',
  'julho',
  'agosto',
  'setembro',
  'outubro',
  'novembro',
  'dezembro',
];

/// The date in words, in lower case: 2024-03-02 is
/// "dois de março de dois mil e vinte e quatro" (date.R22).
///
/// Throws `invalid_input` for a value that is not an existing ISO date
/// (date.R21).
String convertToWords(String value) {
  const fn = 'date.convertToWords';
  if (parseDay(value) == null) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value is not an ISO date',
      rule: 'date.R21',
    );
  }
  final day = int.parse(value.substring(8)) == 1
      ? 'primeiro'
      : number.convertToWords(value.substring(8));
  final month = _months[int.parse(value.substring(5, 7)) - 1];
  return '$day de $month de ${number.convertToWords(value.substring(0, 4))}';
}
