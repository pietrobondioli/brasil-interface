/// State: the 26 states and the Federal District, by IBGE code, abbreviation or
/// name, with region, time zone and capital (state.R1 to R13). Every function
/// reads the fixed tables; none fetches anything.
///
/// Import with a prefix: `import 'package:brasil_interface/state.dart' as state;`
library;

import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/fold.dart';
import 'package:brasil_interface/src/generated/state_data.dart';
import 'package:brasil_interface/src/normalise.dart';
import 'package:brasil_interface/src/uf.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _code = Shape(
  rule: 'state.R4',
  separators: '',
  upper: false,
  pattern: RegExp(r'^[0-9]{2}$'),
);
final Shape _region = Shape(
  rule: 'state.R6',
  separators: '',
  upper: true,
  pattern: RegExp(r'^[A-Z]{1,2}$'),
);

/// One federative unit, as [getByIbgeCode] and [list] give it (state.R1 to
/// R3).
final class StateInfo {
  /// Creates one unit.
  const new({
    required this.ibgeCode,
    required this.uf,
    required this.name,
    required this.region,
  });

  /// The 2-digit IBGE code.
  final String ibgeCode;

  /// The two-letter UF (sigla).
  final String uf;

  /// The name, with accents and upper-case initials (state.R2).
  final String name;

  /// The region code: N, NE, SE, S or CO (state.R3).
  final String region;
}

/// One region: its code and its name (state.R3).
final class RegionInfo {
  /// Creates one region.
  const new({required this.code, required this.name});

  /// The region code: N, NE, SE, S or CO.
  final String code;

  /// The region name, as published by IBGE.
  final String name;
}

StateInfo _info((String, String, String, String, String?, String) row) =>
    StateInfo(ibgeCode: row.$1, uf: row.$2, name: row.$3, region: row.$4);

/// The state with this 2-digit IBGE [code], or `null` when the code is
/// malformed or has no row (state.R4). Never throws.
StateInfo? getByIbgeCode(String code) {
  final key = canonical(code, _code);
  for (final row in stateStates) {
    if (row.$1 == key) return _info(row);
  }
  return null;
}

/// The name of the state with this IBGE [code], or `null` when there is none
/// (state.R2, R4). Never throws.
String? getNameByCode(String code) => getByIbgeCode(code)?.name;

/// The IBGE code of the state called [name], ignoring case, accents and
/// spacing (state.R7). `null` when none matches. Never throws.
String? getCodeByName(String name) {
  final wanted = bounded(name);
  if (wanted == null) return null;
  final key = foldName(wanted);
  for (final row in stateStates) {
    if (foldName(row.$3) == key) return row.$1;
  }
  return null;
}

/// The UTC offset of the state [uf] as `-HH:MM` (state.R8 to R10, R12). Raises
/// `invalid_argument` for a bad UF (state.R5) and `unsupported` for AM, whose
/// two zones have no municipality table (state.R11).
String getTimezone(String uf) {
  final code = ufOf('state.getTimezone', uf, 'state.R5');
  final zone = stateStates.firstWhere((r) => r.$2 == code).$5;
  if (zone == null) {
    throw BrasilInterfaceException(
      ErrorKind.unsupported,
      'state.getTimezone',
      'state.getTimezone: $code has two zones and no municipality table '
          '(DEC-118)',
      rule: 'state.R11',
    );
  }
  return zone;
}

/// The capital of the UF [uf], as a municipality name (state.R13). Raises
/// `invalid_argument` for a bad UF (state.R5). AM has a capital, so it does
/// not raise `unsupported`.
String getCapital(String uf) {
  final code = ufOf('state.getCapital', uf, 'state.R5');
  return stateStates.firstWhere((r) => r.$2 == code).$6;
}

/// The 27 states, in ascending IBGE code order (state.R1 to R3).
List<StateInfo> list() => [for (final row in stateStates) _info(row)];

/// The states of one [region], in ascending IBGE code order. Raises
/// `invalid_argument` for a region that is not N, NE, SE, S or CO (state.R6).
List<StateInfo> listByRegion(String region) {
  // Trimmed first, so the raw length is never capped. canonical then caps the
  // trimmed value at 256 (C-NORM-8); no region is that long, so the result is
  // the same as with no cap.
  final key = canonical(trim(region), _region);
  if (key == null || !stateRegions.containsKey(key)) {
    throw badArgument(
      'state.listByRegion',
      'region',
      'state.R6',
      'region is not N, NE, SE, S or CO',
    );
  }
  return [
    for (final row in stateStates)
      if (row.$4 == key) _info(row),
  ];
}

/// The five regions, in ascending code order (state.R3).
List<RegionInfo> getRegions() => [
  for (final e in stateRegions.entries) RegionInfo(code: e.key, name: e.value),
];
