/// CEP (Brazilian postal code): 8 digits, shown as `00000-000`.
///
/// Import with a prefix: `import 'package:brasil_interface/cep.dart' as cep;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/cep_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'cep.R1',
  separators: ' .-',
  upper: false,
  pattern: RegExp(r'^[0-9]{8}$'),
  steps: const Steps(
    symbol: 'cep.R2',
    alphabet: 'cep.R3',
    length: 'cep.R1',
    chars: digits,
  ),
);
const String _mask = 'ddddd-ddd';

/// Whether [value] is a CEP: 8 digits after normalisation (R1-R5). Checks the
/// shape only, not that the CEP exists. Never throws for a bad value.
bool isValid(String value) => canonical(value, _shape) != null;

/// What [getState] returns: the UF that owns a CEP's range (R19).
final class CepState {
  /// Creates the state of one range.
  const new({required this.uf});

  /// The 2-letter abbreviation (sigla).
  final String uf;
}

String _canonical(String fn, String value) =>
    canonicalOrThrow(fn, value, _shape);

/// Formats [value] as `00000-000` (R6). Checks the shape only. The rule is R2
/// for a symbol, R3 for a letter or other digit, and R1 for a wrong length.
String format(String value) => mask(_mask, _canonical('cep.format', value));

/// The canonical form of [value]: 8 digits, no mask (R16). The same shape check
/// as [format].
String parse(String value) => _canonical('cep.parse', value);

/// The UF that owns the CEP's range (R19). Throws `invalid_input` for a wrong
/// shape (R1 to R3), `out_of_range` for `00000000` to `00999999` (R21), and
/// `unsupported` for a range with no UF (R20).
CepState getState(String value) {
  final s = _canonical('cep.getState', value);
  if (s.compareTo('01000000') < 0) {
    throw const BrasilInterfaceException(
      ErrorKind.outOfRange,
      'cep.getState',
      'cep.getState: 00000000 to 00999999 is out of range',
      rule: 'cep.R21',
    );
  }
  // The table covers 01000000 to 99999999 with no gap (R22): one row matches.
  final uf = [
    for (final (start, end, rowUf, _) in cepCepRanges)
      if (start.compareTo(s) <= 0 && s.compareTo(end) <= 0) rowUf,
  ].first;
  if (uf.isEmpty) {
    throw const BrasilInterfaceException(
      ErrorKind.unsupported,
      'cep.getState',
      'cep.getState: no UF for this CEP range',
      rule: 'cep.R20',
    );
  }
  return CepState(uf: uf);
}

/// Generates 8 random digits (R7). Test data only: the value may be a CEP in
/// use.
String generate({bool formatted = false}) {
  final s = randomChars(8, digits);
  return formatted ? mask(_mask, s) : s;
}
