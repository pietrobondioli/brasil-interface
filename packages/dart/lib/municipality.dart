/// Municipality: the IBGE code, name and UF of the 5,571 municipalities (DTB
/// 2025). Lookups only; a bad key gives `null`, never an error.
///
/// Import with a prefix:
/// `import 'package:brasil_interface/municipality.dart' as municipality;`
library;

import 'package:brasil_interface/src/generated/municipality_data.dart';
import 'package:brasil_interface/src/normalise.dart';
import 'package:brasil_interface/src/uf.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _code = Shape(
  rule: 'municipality.R1',
  separators: '',
  upper: false,
  pattern: RegExp(r'^[0-9]{7}$'),
);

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

/// What [getByCode] returns for a known code.
final class MunicipalityInfo {
  /// Creates the info of one municipality.
  const new({required this.code, required this.name, required this.uf});

  /// The IBGE code: 7 digits, the first two are the UF code.
  final String code;

  /// The name as published by IBGE.
  final String name;

  /// The two-letter UF (sigla).
  final String uf;

  @override
  String toString() => 'MunicipalityInfo(code: $code, name: $name, uf: $uf)';
}

/// The form two names are compared in: one space between words, no accents,
/// ASCII lower case (R3).
String _fold(String name) {
  return String.fromCharCodes(
    collapse(name).runes.map((r) {
      final lower = r >= 0x41 && r <= 0x5A ? r + 0x20 : r;
      return _base[lower] ?? lower;
    }),
  );
}

/// The municipality with IBGE [code], or `null` when the code is malformed or
/// has no row (R7). Never throws.
MunicipalityInfo? getByCode(String code) {
  final s = canonical(code, _code);
  for (final (known, name, uf) in municipalityMunicipalities) {
    if (known == s) return MunicipalityInfo(code: known, name: name, uf: uf);
  }
  return null;
}

/// The code of the municipality called [name] in [uf], ignoring case, accents
/// and spacing (R3). `null` when none matches. Throws `invalid_argument` for a
/// bad [uf] (R2).
String? getCodeByName(String name, String uf) {
  final state = ufOf('municipality.getCodeByName', uf);
  final wanted = bounded(name);
  if (wanted == null || wanted.isEmpty) return null;
  final key = _fold(wanted);
  for (final (code, known, rowUf) in municipalityMunicipalities) {
    if (rowUf == state && _fold(known) == key) return code;
  }
  return null;
}
