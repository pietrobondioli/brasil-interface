/// E-mail address: the WHATWG "valid e-mail address" syntax, ASCII only
/// (DEC-46). Checks the syntax only: no DNS and no mailbox check (R12).
///
/// Import with a prefix: `import 'package:brasil_interface/email.dart' as email;`
library;

import 'package:brasil_interface/src/normalise.dart';

/// The WHATWG grammar as a regular expression (R3). Labels are checked by R4.
final RegExp _pattern = RegExp(
  r"^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@"
  '[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?'
  r'(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$',
);

/// Whether [value] is a valid e-mail address (R1-R9, R11). A value over 256
/// code points is false before the trim (R2). Never throws for a bad value.
bool isValid(String value) {
  final s = bounded(value);
  return s != null && _pattern.hasMatch(s);
}
