/// DDD area codes: the DDD of a municipality, the UFs of a DDD, and the DDDs
/// of a UF (areaCode.R1 to R4).
///
/// Import with a prefix:
/// `import 'package:brasil_interface/area_code.dart' as area_code;`
library;

import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/area_code_data.dart';
import 'package:brasil_interface/src/normalise.dart';
import 'package:brasil_interface/src/uf.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _code = Shape(
  rule: 'areaCode.R3',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{7}$'),
);
final Shape _ddd = Shape(
  rule: 'areaCode.R4',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{2}$'),
);

/// What [getInfo] returns: a DDD and the UFs it covers.
final class AreaCodeInfo {
  /// Creates the info of one DDD.
  const new({required this.ddd, required this.states});

  /// The 2-digit DDD.
  final String ddd;

  /// The UFs, sorted, with no repeats: one or two.
  final List<String> states;
}

/// The DDD of the municipality with IBGE [code], or `null` when the code is
/// malformed or has no row (R2, R3). Never throws.
String? getByMunicipalityCode(String code) {
  final s = canonical(code, _code);
  for (final (known, ddd, _) in areaCodeAreaCodes) {
    if (known == s) return ddd;
  }
  return null;
}

/// The DDD with its UFs (R1, R4). Throws `invalid_input` with R4 for a wrong
/// shape, and with R1 for a two-digit value that is not one of the 67 DDDs.
AreaCodeInfo getInfo(String ddd) {
  final s = canonicalOrThrow('areaCode.getInfo', ddd, _ddd);
  final states = <String>{
    for (final (_, known, uf) in areaCodeAreaCodes)
      if (known == s) uf,
  }.toList()..sort();
  if (states.isEmpty) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidInput,
      'areaCode.getInfo',
      'areaCode.getInfo: not one of the 67 DDDs',
      rule: 'areaCode.R1',
    );
  }
  return AreaCodeInfo(ddd: s, states: states);
}

/// The DDDs with a current municipality in [uf], sorted (R2). Throws
/// `invalid_argument` for an unknown UF (C-NORM-9).
List<String> listByState(String uf) {
  final state = ufOf('areaCode.listByState', uf);
  return <String>{
    for (final (_, ddd, row) in areaCodeAreaCodes)
      if (row == state) ddd,
  }.toList()..sort();
}
