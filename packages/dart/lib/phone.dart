/// Phone number (telefone): a DDD and a fixed (8 digits) or mobile (9 digits)
/// subscriber number, under the Anatel numbering plan.
///
/// Import with a prefix: `import 'package:brasil_interface/phone.dart' as phone;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/phone_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

// Separators (C-NORM-3): parentheses, hyphen and space. `+` is never a
// separator (phone.R2).
final Shape _shape = Shape(
  rule: 'phone.R1',
  separators: '() -',
  upper: false,
  pattern: RegExp(r'^[0-9]{10,11}$'),
);

final RegExp _mobileStart = RegExp('^[789]');
final RegExp _fixedStart = RegExp('^[2-6]');
final List<String> _ddds = phoneAreaCodes.keys.toList();

/// The subscriber rule (R4, R5): 9 digits starting 7-9, or 8 digits starting
/// 2-6.
bool _subscriberOk(String s) {
  final subscriber = s.substring(2);
  return s.length == 11
      ? _mobileStart.hasMatch(subscriber)
      : _fixedStart.hasMatch(subscriber);
}

/// `DD NNNN-NNNN` for a fixed number, `DD NNNNN-NNNN` for a mobile one (R10).
String _display(String s) =>
    mask(s.length == 10 ? 'dd dddd-dddd' : 'dd ddddd-dddd', s);

/// The canonical form of [value], or `invalid_input` raised by [fn]: rule R2
/// for a `+`, R1 for any other shape error.
String _shapeOrThrow(String fn, String value) {
  final s = canonical(value, _shape);
  if (s != null) return s;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: value.contains('+') ? 'phone.R2' : 'phone.R1',
  );
}

/// The error for `removeInternationalDialingCode` when nothing is left (R9).
BrasilInterfaceException _noNumber(String why) => BrasilInterfaceException(
  ErrorKind.invalidInput,
  'phone.removeInternationalDialingCode',
  'phone.removeInternationalDialingCode: $why',
  rule: 'phone.R9',
);

/// Whether [value] is a valid phone number: a DDD from the table and a
/// subscriber number of the right shape (R1-R6, R8). Never throws for a bad
/// value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null &&
      phoneAreaCodes.containsKey(s.substring(0, 2)) &&
      _subscriberOk(s);
}

/// Formats as `DD NNNN-NNNN` (fixed) or `DD NNNNN-NNNN` (mobile). Checks the
/// shape and the subscriber rule only, not the DDD (R10). Throws
/// [BrasilInterfaceException] (`invalid_input`) otherwise.
String format(String value) {
  const fn = 'phone.format';
  final s = _shapeOrThrow(fn, value);
  if (!_subscriberOk(s)) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: subscriber shape is wrong',
      rule: s.length == 11 ? 'phone.R4' : 'phone.R5',
    );
  }
  return _display(s);
}

/// Removes a leading `+55` and the blanks after it (R9). Any other value comes
/// back trimmed and unchanged. Throws [BrasilInterfaceException]
/// (`invalid_input`) for an empty value, or one with nothing after `+55`.
String removeInternationalDialingCode(String value) {
  final t = bounded(value);
  if (t == null || t.isEmpty) throw _noNumber('value is empty');
  if (!t.startsWith('+55')) return t;
  final rest = trim(t.substring(3));
  if (rest.isEmpty) throw _noNumber('nothing after +55');
  return rest;
}

/// Generates a valid mobile phone number: a random DDD from the table and a
/// subscriber starting with 9. Test data only: a generated number can belong
/// to a real person.
String generate({bool formatted = false}) {
  final s = '${_ddds[randomIndex(_ddds.length)]}9${randomChars(8, digits)}';
  return formatted ? _display(s) : s;
}
