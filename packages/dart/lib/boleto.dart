/// Boleto: the barcode (44 digits) or the payment line (47 or 48 digits) of a
/// bank slip (boleto bancario) or of a utility bill (arrecadacao). Checks the
/// check digits and reads the fields of the barcode.
///
/// Import with a prefix:
/// `import 'package:brasil_interface/boleto.dart' as boleto;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/iso_date.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// What [getInfo] returns for a valid boleto. Fields that a kind of boleto
/// does not have are `null`.
final class BoletoInfo {
  /// Creates the info of one boleto.
  const new({
    required this.type,
    required this.bankCode,
    required this.currency,
    required this.dueDate,
    required this.amount,
    required this.freeField,
    required this.segment,
    required this.valueType,
    required this.reference,
    required this.companyId,
  });

  /// `bancario` or `arrecadacao`.
  final String type;

  /// The three-digit bank code (`bancario` only).
  final String? bankCode;

  /// The currency digit (`bancario` only); `9` is the real.
  final String? currency;

  /// The due date as an ISO date, or `null` when the boleto has none.
  final String? dueDate;

  /// The amount in reais, such as `12.34`, or `null` when there is none.
  final String? amount;

  /// The free field of the barcode.
  final String freeField;

  /// The segment digit (`arrecadacao` only).
  final String? segment;

  /// The value type digit (`arrecadacao` only).
  final String? valueType;

  /// The reference number (`arrecadacao` with no amount).
  final String? reference;

  /// The company id (`arrecadacao` only).
  final String? companyId;

  @override
  String toString() =>
      'BoletoInfo(type: $type, bankCode: $bankCode, '
      'currency: $currency, dueDate: $dueDate, amount: $amount, '
      'freeField: $freeField, segment: $segment, '
      'valueType: $valueType, reference: $reference, '
      'companyId: $companyId)';
}

// R1, R2: 44, 47 or 48 digits.
final Shape _shape = Shape(
  rule: 'boleto.R1',
  separators: '.- ',
  upper: false,
  pattern: RegExp(r'^(?:[0-9]{44}|[0-9]{47,48})$'),
  steps: const Steps(
    symbol: 'boleto.R2',
    alphabet: 'boleto.R2',
    length: 'boleto.R1',
    chars: digits,
  ),
);
const int _bankLine = 47;
const int _slipLine = 48;

/// The three fields of a bank line that end in a check digit (R6).
const List<(int, int)> _bankFields = [(0, 10), (10, 21), (21, 32)];
const List<int> _slipBlocks = [0, 12, 24, 36];
// The four blocks of 11 digits of an arrecadacao barcode (R24).
const List<int> _slipBarcodeBlocks = [0, 11, 22, 33];
// The first digit of a bank barcode, never 8 or 9 (R26, DEC-301).
const String _bankFirst = '01234567';
// The first digit of the factor in generate: 1 to 9 (R20, DEC-301).
const String _factorFirst = '123456789';
final RegExp _leadingZeros = RegExp('^0+(?=[0-9])');

final int _base = dayOf('1997-10-07'); // factor 0 (R13)
final int _restart = dayOf('2025-02-22'); // factor 1000 again (R19)
const int _cycle = 9000;

/// Mod-10 digit: weights 2 and 1 from the right; products above 9 are summed
/// by their digits (R5, R9).
int _mod10(String s) {
  var sum = 0;
  for (var i = 0; i < s.length; i++) {
    final product = valueAt(s, s.length - 1 - i) * (i.isEven ? 2 : 1);
    sum += product > 9 ? product - 9 : product;
  }
  return (10 - sum % 10) % 10;
}

/// Weighted sum with weights 2 to 9 from the right, repeated (R4, R9).
int _cyclicSum(String s) {
  var sum = 0;
  for (var i = 0; i < s.length; i++) {
    sum += valueAt(s, i) * (2 + (s.length - 1 - i) % 8);
  }
  return sum;
}

/// Whether every part ends in the digit [check] gives for the rest of it.
bool _partsOk(List<String> parts, int Function(String) check) {
  return parts.every((p) {
    return check(p.substring(0, p.length - 1)) == valueAt(p, p.length - 1);
  });
}

/// Mod-11 digit of the cyclic sum (R4).
int _mod11Cyclic(String s) => mod11(_cyclicSum(s));

/// The DAC of a bank barcode, from the 43 digits around it: 1 where mod 11
/// gives 0 (R4).
int _bankDac(String s) {
  final dac = _mod11Cyclic(s);
  return dac == 0 ? 1 : dac;
}

/// The check of the arrecadacao blocks: mod 10 for identifiers 6 and 7, mod 11
/// for 8 and 9 (R8, R10).
int Function(String) _blockCheck(String s) =>
    '67'.contains(s[2]) ? _mod10 : _mod11Cyclic;

/// The 44 digits of the barcode behind a line, or the barcode itself (R6,
/// R10).
String _barcodeOf(String s) {
  if (s.length == _slipLine) {
    return _slipBlocks.map((at) => s.substring(at, at + 11)).join();
  }
  if (s.length == _bankLine) {
    return s.substring(0, 4) +
        s.substring(32) +
        s.substring(4, 9) +
        s.substring(10, 20) +
        s.substring(21, 31);
  }
  return s;
}

/// The rule the first digits of [s] break for its length, or null (R3, R8).
String? _kindRule(String s) {
  final slip = s.startsWith('8');
  if (s.length == (slip ? _bankLine : _slipLine)) return 'boleto.R3';
  return slip && !'6789'.contains(s[2]) ? 'boleto.R8' : null;
}

/// The rule of the first check digit of [s] that is wrong, or null (R4, R5, R9,
/// R10).
String? _wrongDigitRule(String s) {
  final barcode = _barcodeOf(s);
  final bank = !s.startsWith('8');
  final dvAt = bank ? 4 : 3;
  final rest = barcode.substring(0, dvAt) + barcode.substring(dvAt + 1);
  final dv = valueAt(barcode, dvAt);
  if (bank) {
    if (_bankDac(rest) != dv) return 'boleto.R4';
    final fields = s.length == _bankLine
        ? [for (final (a, b) in _bankFields) s.substring(a, b)]
        : <String>[];
    return _partsOk(fields, _mod10) ? null : 'boleto.R5';
  }
  final check = _blockCheck(s);
  if (check(rest) != dv) return 'boleto.R9';
  final blocks = s.length == _slipLine
      ? [for (final at in _slipBlocks) s.substring(at, at + 12)]
      : <String>[];
  return _partsOk(blocks, check) ? null : 'boleto.R10';
}

/// The 44 digits of a barcode, or `invalid_input` raised by [fn]: a payment
/// line is not a barcode (R15).
String _barcodeOrThrow(String fn, String value) {
  final s = canonicalOrThrow(fn, value, _shape);
  if (s.length == 44) return s;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value is a payment line, not a barcode',
    rule: 'boleto.R15',
  );
}

/// Digits of centavos as an amount with two decimal places (R16, R22).
String _amountOf(String cents) {
  final whole = cents
      .substring(0, cents.length - 2)
      .replaceFirst(_leadingZeros, '');
  return '$whole.${cents.substring(cents.length - 2)}';
}

/// A `boleto.getInfo` error of [kind].
BrasilInterfaceException _fail(ErrorKind kind, String rule, String message) {
  return BrasilInterfaceException(
    kind,
    'boleto.getInfo',
    'boleto.getInfo: $message',
    rule: rule,
  );
}

/// The due date of a factor (R13, R18 to R20): the one in the 9000 days that
/// start at [from].
String? _dueDate(int factor, int from) {
  if (factor == 0) return null;
  if (factor < 1000) {
    throw _fail(
      ErrorKind.invalidInput,
      'boleto.R20',
      'the due-date factor is not 0000 or 1000 to 9999',
    );
  }
  final first = from - _base;
  final day = from + (((factor - first) % _cycle) + _cycle) % _cycle;
  if (!inRange(day)) {
    throw badArgument(
      'boleto.getInfo',
      'asOf',
      'boleto.R19',
      'asOf puts the due date outside years 0001 to 9999',
    );
  }
  return isoDate(day);
}

/// The first day of the window a due date is in: around [asOf], or the last
/// known cycle (R19).
int _windowStart(String? asOf) {
  if (asOf == null) return _restart;
  final day = parseDay(asOf);
  if (day == null) {
    throw badArgument(
      'boleto.getInfo',
      'asOf',
      'C-OPT-2',
      'asOf is not an ISO date',
    );
  }
  return day - _cycle ~/ 2 + 1;
}

/// The fields of an arrecadacao barcode (R21, R22).
BoletoInfo _slipInfo(String barcode) {
  final segment = barcode[1];
  final valueType = barcode[2];
  final value = barcode.substring(4, 15);
  final isAmount = '68'.contains(valueType);
  final companyEnd = segment == '6' ? 23 : 19;
  return BoletoInfo(
    type: 'arrecadacao',
    bankCode: null,
    currency: null,
    dueDate: null,
    amount: isAmount ? _amountOf(value) : null,
    freeField: barcode.substring(companyEnd),
    segment: segment,
    valueType: valueType,
    reference: isAmount ? null : value,
    companyId: barcode.substring(15, companyEnd),
  );
}

/// Whether [value] is a boleto whose check digits match (R15). Never throws
/// for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _kindRule(s) == null && _wrongDigitRule(s) == null;
}

/// The barcode only, 44 digits. No check digit is checked (R15). Throws
/// `invalid_input` for a bad shape.
String parse(String value) => _barcodeOrThrow('boleto.parse', value);

/// The fields of a valid boleto. [asOf] (an ISO date) picks the 9000-day window
/// of the due date (R19). Throws `invalid_input`, `invalid_check_digit`,
/// `invalid_argument` or `unsupported` (bank 988 is on hold).
BoletoInfo getInfo(String value, {String? asOf}) {
  final from = _windowStart(asOf);
  final s = canonicalOrThrow('boleto.getInfo', value, _shape);
  final kindRule = _kindRule(s);
  if (kindRule != null) {
    throw _fail(
      ErrorKind.invalidInput,
      kindRule,
      'value is not a barcode or a payment line',
    );
  }
  final digitRule = _wrongDigitRule(s);
  if (digitRule != null) {
    throw _fail(
      ErrorKind.invalidCheckDigit,
      digitRule,
      'check digits do not match',
    );
  }
  final barcode = _barcodeOf(s);
  if (barcode.startsWith('8')) return _slipInfo(barcode);
  final bankCode = barcode.substring(0, 3);
  if (bankCode == '988') {
    throw _fail(
      ErrorKind.unsupported,
      'boleto.R17',
      'the fields of bank 988 are on hold',
    );
  }
  return BoletoInfo(
    type: 'bancario',
    bankCode: bankCode,
    currency: barcode[3],
    dueDate: _dueDate(int.parse(barcode.substring(5, 9)), from),
    amount: _amountOf(barcode.substring(9, 19)),
    freeField: barcode.substring(19),
    segment: null,
    valueType: null,
    reference: null,
    companyId: null,
  );
}

/// The masked digitable line of a barcode: the bank layout (R25), or four
/// blocks of an arrecadacao (R24, R25).
String _ldOf(String s) {
  if (s.startsWith('8')) {
    final check = _blockCheck(s);
    return _slipBarcodeBlocks
        .map((at) {
          final block = s.substring(at, at + 11);
          return '$block-${check(block)}';
        })
        .join(' ');
  }
  String withDv(String field) => field + _mod10(field).toString();
  final a = withDv(s.substring(0, 4) + s.substring(19, 24));
  final b = withDv(s.substring(24, 34));
  final c = withDv(s.substring(34, 44));
  return '${mask('ddddd.ddddd', a)} ${mask('ddddd.dddddd', b)} '
      '${mask('ddddd.dddddd', c)} ${s[4]} ${s.substring(5, 19)}';
}

/// The masked digitable line of a 44-digit barcode. Checks the shape only, not
/// the check digits. Throws `invalid_input` for a bad shape, and for an
/// arrecadacao identifier outside 6 to 9 (R8).
String format(String value) {
  final s = _barcodeOrThrow('boleto.format', value);
  final rule = _kindRule(s);
  if (rule != null) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      'boleto.format',
      'boleto.format: the identifier of an arrecadacao barcode is not 6 to 9',
      rule: rule,
    );
  }
  return _ldOf(s);
}

/// Generates a random bank barcode of 44 digits, or its masked line with
/// [formatted]. Test data only: it passes [isValid] (R4, R26).
String generate({bool formatted = false}) {
  final body =
      '${randomChars(1, _bankFirst)}${randomChars(2, digits)}'
      '9${randomChars(1, _factorFirst)}${randomChars(38, digits)}';
  final barcode =
      body.substring(0, 4) + _bankDac(body).toString() + body.substring(4);
  return formatted ? _ldOf(barcode) : barcode;
}
