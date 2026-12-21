/// Calendar days as whole numbers: days since 1970-01-01, Gregorian, with no
/// time and no time zone (C-SIG-10).
library;

const int _dayMs = 86400000;
final RegExp _iso = RegExp(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$');

/// The day of year [y], month [m], day [d]. The date must exist.
int dayFrom(int y, int m, int d) =>
    DateTime.utc(y, m, d).millisecondsSinceEpoch ~/ _dayMs;

/// The day of an ISO date known to exist.
int dayOf(String iso) => dayFrom(
  int.parse(iso.substring(0, 4)),
  int.parse(iso.substring(5, 7)),
  int.parse(iso.substring(8, 10)),
);

/// The ISO date of a day.
String isoDate(int day) {
  final d = DateTime.fromMillisecondsSinceEpoch(day * _dayMs, isUtc: true);
  String two(int n) => n.toString().padLeft(2, '0');
  return '${d.year.toString().padLeft(4, '0')}-${two(d.month)}-${two(d.day)}';
}

/// The day of [value], or null when it is not the ISO date of a real day in
/// years 0001 to 9999 (C-SIG-10).
int? parseDay(String value) {
  if (!_iso.hasMatch(value) || value.startsWith('0000')) return null;
  final day = dayOf(value);
  // DateTime rolls 30 February over to March, so the day must print back as it
  // came.
  return isoDate(day) == value ? day : null;
}

/// 0 for Sunday to 6 for Saturday.
int weekday(int day) =>
    DateTime.fromMillisecondsSinceEpoch(day * _dayMs, isUtc: true).weekday % 7;

/// Whether [day] has an ISO date, in years 0001 to 9999 (C-SIG-10).
bool inRange(int day) =>
    day >= dayOf('0001-01-01') && day <= dayOf('9999-12-31');
