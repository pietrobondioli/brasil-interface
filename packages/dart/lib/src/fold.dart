import 'package:brasil_interface/src/normalise.dart';

/// The accented letters that fold, by base letter (C-NORM-10).
const Map<String, String> _accents = {
  'a': 'áàâãäÁÀÂÃÄ',
  'c': 'çÇ',
  'e': 'éêÉÊ',
  'i': 'íÍ',
  'o': 'óôõÓÔÕ',
  'u': 'úüÚÜ',
};

final Map<int, int> _base = {
  for (final e in _accents.entries)
    for (final c in e.value.runes) c: e.key.codeUnitAt(0),
};

/// The form two names are compared in: one space between words, no accents,
/// ASCII lower case (municipality.R3, state.R7).
String foldName(String name) {
  return String.fromCharCodes(
    collapse(name).runes.map((r) {
      final lower = r >= 0x41 && r <= 0x5A ? r + 0x20 : r;
      return _base[lower] ?? lower;
    }),
  );
}
