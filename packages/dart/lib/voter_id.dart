/// Voter ID (titulo de eleitor): 12 digits, a UF code at positions 9-10, 2
/// check digits.
///
/// {@canonicalFor errors.BrasilInterfaceException}
/// {@canonicalFor errors.ErrorKind}
/// {@canonicalFor mode.Mode}
///
/// Import with a prefix:
/// `import 'package:brasil_interface/voter_id.dart' as voter_id;` and
/// `voter_id.Mode.strict` for the strict mode.
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/voter_id_data.dart';
import 'package:brasil_interface/src/mode.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;
export 'package:brasil_interface/src/mode.dart';

final Shape _shape = Shape(
  rule: 'voterId.R1',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{12}$'),
  steps: const Steps(
    symbol: 'voterId.R2',
    alphabet: 'voterId.R2',
    length: 'voterId.R1',
    chars: digits,
  ),
);
const List<int> _w1 = [2, 3, 4, 5, 6, 7, 8, 9];
const List<int> _w2 = [7, 8, 9];

/// What [getInfo] returns for a valid voter ID.
final class VoterIdInfo {
  /// Creates the info of one voter ID.
  const new({required this.uf});

  /// The two-letter UF of issue, or `Exterior` for UF code 28.
  final String uf;

  @override
  String toString() => 'VoterIdInfo(uf: $uf)';
}

String _uf(String s) => s.substring(8, 10);

/// Digits accepted for remainder `sum mod 11` (R7). Remainder 10 gives 0.
/// Remainder 0 gives 0 or 1 for SP and MG (strict: 1 only). Other remainders
/// give themselves.
List<int> _accepted(int sum, String uf, Mode mode) {
  final r = sum % 11;
  if (r == 10) return const [0];
  if (r == 0 && (uf == '01' || uf == '02')) {
    return mode == Mode.strict ? const [1] : const [0, 1];
  }
  return [r];
}

/// The rule of the first check digit wrong in [mode], or null (R5, R6). DV2
/// reads DV1 as it is.
String? _wrongDigitRule(String s, Mode mode) {
  final uf = _uf(s);
  final sum1 = weightedSum(s.substring(0, 8), _w1);
  if (!_accepted(sum1, uf, mode).contains(valueAt(s, 10))) return 'voterId.R5';
  final sum2 = weightedSum(s.substring(8, 11), _w2);
  return _accepted(sum2, uf, mode).contains(valueAt(s, 11))
      ? null
      : 'voterId.R6';
}

/// Whether [value] is a valid voter ID: 12 digits after normalisation, a listed
/// UF code, and both check digits right in [mode]. Never throws for a bad
/// value.
bool isValid(String value, {Mode mode = Mode.permissive}) {
  final s = canonical(value, _shape);
  return s != null &&
      voterIdUfCodes.containsKey(_uf(s)) &&
      _wrongDigitRule(s, mode) == null;
}

/// The canonical form (12 digits) of [value]. Checks the shape only.
String parse(String value) => canonicalOrThrow('voterId.parse', value, _shape);

/// Generates a voter ID that is valid in every mode, with a UF code from 01 to
/// 28. Test data only.
String generate() {
  final ufs = voterIdUfCodes.keys.toList();
  final uf = ufs[randomIndex(ufs.length)];
  final head = '${randomChars(8, digits)}$uf';
  final dv1 = _accepted(
    weightedSum(head.substring(0, 8), _w1),
    uf,
    Mode.strict,
  ).first;
  final dv2 = _accepted(
    weightedSum('${head.substring(8)}$dv1', _w2),
    uf,
    Mode.strict,
  ).first;
  return '$head$dv1$dv2';
}

/// The UF of issue of a valid voter ID. Throws `invalid_input` for a bad shape
/// or a UF code outside 01-28, and `invalid_check_digit` for wrong check digits
/// (permissive mode).
VoterIdInfo getInfo(String value) {
  final s = canonicalOrThrow('voterId.getInfo', value, _shape);
  final uf = voterIdUfCodes[_uf(s)];
  if (uf == null) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidInput,
      'voterId.getInfo',
      'voterId.getInfo: UF code is outside 01-28',
      rule: 'voterId.R4',
    );
  }
  final rule = _wrongDigitRule(s, Mode.permissive);
  if (rule != null) {
    throw BrasilInterfaceException(
      ErrorKind.invalidCheckDigit,
      'voterId.getInfo',
      'voterId.getInfo: check digits do not match',
      rule: rule,
    );
  }
  return VoterIdInfo(uf: uf);
}
