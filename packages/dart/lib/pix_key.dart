/// Pix key: the value that names an account in Pix. Checks the format of the
/// five types (phone, e-mail, CPF, CNPJ and random key) and not the DICT
/// registration (pixKey.R1 to R9).
///
/// Import with a prefix:
/// `import 'package:brasil_interface/pix_key.dart' as pix_key;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/pix_key_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// What [getInfo] returns for a valid key: `phone`, `email`, `cpf`, `cnpj` or
/// `random`.
final class PixKeyInfo {
  /// Creates the info of one key.
  const new({required this.type});

  /// The type of the key.
  final String type;

  @override
  String toString() => 'PixKeyInfo(type: $type)';
}

/// The type of a key that passes its format, or the rule it fails.
typedef _Reading = ({String? type, String? rule});

// R2: the DDD must be one of the 67 codes of the table (strict mode, DEC-65).
final Set<String> _ddds = {for (final (ddd,) in pixKeyAreaCodes) ddd};
final RegExp _phone = RegExp(r'^\+55[1-9]{2}9[0-9]{8}$');
// DEC-304: printable ASCII with no space. The "@" is checked by R9 on its own.
final RegExp _email = RegExp(r'^[\x21-\x7E]+$');
const int _emailMax = 77;
final RegExp _cpf = RegExp(r'^[0-9]{11}$');
final RegExp _cnpj = RegExp(r'^[0-9A-Z]{14}$');
final RegExp _randomKey = RegExp(
  r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
);
const List<int> _cpfDv1 = [10, 9, 8, 7, 6, 5, 4, 3, 2];
const List<int> _cpfDv2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2];
const List<int> _cnpjDv1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
const List<int> _cnpjDv2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

/// R4: 11 digits, not all the same, with the two check digits of a CPF (R3 to
/// R5). DEC-303.
bool _cpfOk(String s) =>
    _cpf.hasMatch(s) &&
    !allSame(s) &&
    mod11(weightedSum(s.substring(0, 9), _cpfDv1)) == valueAt(s, 9) &&
    mod11(weightedSum(s.substring(0, 10), _cpfDv2)) == valueAt(s, 10);

/// R5: 14 characters `0-9` and `A-Z`, with the two check digits of a CNPJ (R5,
/// R6). DEC-303.
bool _cnpjOk(String s) =>
    _cnpj.hasMatch(s) &&
    mod11(weightedSum(s.substring(0, 12), _cnpjDv1)) == valueAt(s, 12) &&
    mod11(weightedSum(s.substring(0, 13), _cnpjDv2)) == valueAt(s, 13);

/// R3, R9: exactly one `@` with a part on each side, then printable ASCII of
/// at most 77 characters.
_Reading _emailReading(String s) {
  final parts = s.split('@');
  if (parts.length != 2 || parts.any((p) => p.isEmpty)) {
    return (type: null, rule: 'pixKey.R9');
  }
  return _email.hasMatch(s) && s.runes.length <= _emailMax
      ? (type: 'email', rule: null)
      : (type: null, rule: 'pixKey.R3');
}

/// The type of a value that passes its format, or the rule it fails (R1 to R6,
/// R9). Lengths count characters, not UTF-16 units.
_Reading _reading(String value) {
  final s = bounded(value);
  if (s == null) return (type: null, rule: 'pixKey.R1');
  if (s.startsWith('+')) {
    return _phone.hasMatch(s) && _ddds.contains(s.substring(3, 5))
        ? (type: 'phone', rule: null)
        : (type: null, rule: 'pixKey.R2');
  }
  if (s.contains('@')) return _emailReading(s);
  switch (s.runes.length) {
    case 11:
      return _cpfOk(s)
          ? (type: 'cpf', rule: null)
          : (type: null, rule: 'pixKey.R4');
    case 14:
      return _cnpjOk(s)
          ? (type: 'cnpj', rule: null)
          : (type: null, rule: 'pixKey.R5');
    case 36:
      return _randomKey.hasMatch(s)
          ? (type: 'random', rule: null)
          : (type: null, rule: 'pixKey.R6');
    default:
      return (type: null, rule: 'pixKey.R1');
  }
}

/// Whether [value] is a Pix key of one of the five types, by format (R1 to
/// R9). Never throws for a bad value.
bool isValid(String value) => _reading(value).type != null;

/// The type of a key that is valid by format. Throws `invalid_input` for any
/// other value, with the rule it fails (R8).
PixKeyInfo getInfo(String value) {
  final r = _reading(value);
  final type = r.type;
  if (type == null) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      'pixKey.getInfo',
      'pixKey.getInfo: the value is not a Pix key',
      rule: r.rule!,
    );
  }
  return PixKeyInfo(type: type);
}
