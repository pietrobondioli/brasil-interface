/// Credit card number (PAN): 12 to 19 digits with a Luhn check digit. Checks
/// the format and the digit only, not the brand or the issuer (creditCard.R1
/// to R7).
///
/// Import with a prefix:
/// `import 'package:brasil_interface/credit_card.dart' as credit_card;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/normalise.dart';

final Shape _shape = Shape(
  rule: 'creditCard.R1',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{12,19}$'),
);

/// Whether the Luhn sum of [s] is a multiple of 10 (R3, R4). Counting from the
/// right, every second digit is doubled, and 9 is taken off a result above 9.
bool _luhnOk(String s) {
  var sum = 0;
  for (var i = 0; i < s.length; i++) {
    final d = valueAt(s, s.length - 1 - i);
    final step = i.isOdd ? d * 2 : d;
    sum += step > 9 ? step - 9 : step;
  }
  return sum % 10 == 0;
}

/// Whether [value] is a card number of 12 to 19 digits that passes the Luhn
/// check (R1 to R4). Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _luhnOk(s);
}
