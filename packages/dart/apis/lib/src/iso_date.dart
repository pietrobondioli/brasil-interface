/// Calendar days as whole numbers: days since 1970-01-01, Gregorian, with no
/// time and no time zone (C-SIG-10).
library;

const int _dayMs = 86400000;
final RegExp _iso = RegExp(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$');

/// The day of year [y], month [m], day [d]. The date must exist.
int dayFrom(int y, int m, int d) =>
    DateTime.utc(y, m, d).millisecondsSinceEpoch ~/ _dayMs;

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
  final day = dayFrom(
    int.parse(value.substring(0, 4)),
    int.parse(value.substring(5, 7)),
    int.parse(value.substring(8, 10)),
  );
  // DateTime rolls 30 February over to March, so the day must print back as it
  // came.
  return isoDate(day) == value ? day : null;
}

/// The same day ten years later; 29 February gives 1 March.
int tenYearsLater(int day) {
  final d = DateTime.fromMillisecondsSinceEpoch(day * _dayMs, isUtc: true);
  return dayFrom(d.year + 10, d.month, d.day);
}

/// The ISO date [day] as `dd/MM/yyyy`, the form the BCB API reads.
String brazilian(int day) {
  final iso = isoDate(day);
  return '${iso.substring(8)}/${iso.substring(5, 7)}/${iso.substring(0, 4)}';
}
