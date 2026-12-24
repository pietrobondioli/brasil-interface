/// Municipality: the IBGE code, name and UF of the 5,571 municipalities (DTB
/// 2025). Lookups only; a bad key gives `null`, never an error.
///
/// Import with a prefix:
/// `import 'package:brasil_interface/municipality.dart' as municipality;`
library;

import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/fold.dart';
import 'package:brasil_interface/src/generated/area_code_data.dart';
import 'package:brasil_interface/src/generated/municipality_data.dart';
import 'package:brasil_interface/src/normalise.dart';
import 'package:brasil_interface/src/uf.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _code = Shape(
  rule: 'municipality.R1',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{7}$'),
);
final Shape _ddd = Shape(
  rule: 'municipality.R11',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{2}$'),
);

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
  final key = foldName(wanted);
  for (final (code, known, rowUf) in municipalityMunicipalities) {
    if (rowUf == state && foldName(known) == key) return code;
  }
  return null;
}

/// Every municipality, in code order (R10). Never throws.
List<MunicipalityInfo> list() => [
  for (final (code, name, uf) in municipalityMunicipalities)
    MunicipalityInfo(code: code, name: name, uf: uf),
];

/// The municipalities of one DDD, in code order (R11). Throws
/// `invalid_input` for a wrong shape, and for a two-digit value that is not one
/// of the 67 DDDs.
List<MunicipalityInfo> listByAreaCode(String ddd) {
  final s = canonicalOrThrow('municipality.listByAreaCode', ddd, _ddd);
  final codes = <String>{
    for (final (code, known, _) in areaCodeAreaCodes)
      if (known == s) code,
  };
  if (codes.isEmpty) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidInput,
      'municipality.listByAreaCode',
      'municipality.listByAreaCode: not one of the 67 DDDs',
      rule: 'municipality.R11',
    );
  }
  return [
    for (final row in list())
      if (codes.contains(row.code)) row,
  ];
}
