/// Pix code (BR Code): the text of a static Pix payment code, its check (CRC)
/// and the fields it carries. Lengths count characters, ASCII only (R2).
///
/// Import with a prefix:
/// `import 'package:brasil_interface/pix_code.dart' as pix_code;`
library;

import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// What [build] writes into a static code. [amount], [txid] and [description]
/// are optional.
final class PixCodeInput {
  /// Creates the input of one static code.
  const new({
    required this.pixKey,
    required this.merchantName,
    required this.merchantCity,
    this.amount,
    this.txid,
    this.description,
  });

  /// The Pix key (field 26, 01): 1 to 77 characters, no space.
  final String? pixKey;

  /// The merchant name (59): 1 to 25 printable characters.
  final String? merchantName;

  /// The merchant city (60): 1 to 15 printable characters.
  final String? merchantCity;

  /// The amount in reais, such as `10.50` (54), when there is one.
  final String? amount;

  /// The transaction id (62 05): `***` or 1 to 25 letters and digits.
  final String? txid;

  /// The description (26 02): 1 to 72 printable characters.
  final String? description;

  @override
  String toString() =>
      'PixCodeInput(pixKey: $pixKey, merchantName: $merchantName, '
      'merchantCity: $merchantCity, amount: $amount, txid: $txid, '
      'description: $description)';
}

/// What [getInfo] returns for a valid Pix code.
final class PixCodeInfo {
  /// Creates the info of one Pix code.
  const new({
    required this.pixKey,
    required this.url,
    required this.description,
    required this.amount,
    required this.txid,
    required this.merchantName,
    required this.merchantCity,
  });

  /// The Pix key (26 01), when the code has one.
  final String? pixKey;

  /// The URL of a dynamic code (26 25), when the code has one.
  final String? url;

  /// The description (26 02), when there is one.
  final String? description;

  /// The amount (54), when there is one.
  final String? amount;

  /// The transaction id (62 05).
  final String txid;

  /// The merchant name (59).
  final String merchantName;

  /// The merchant city (60).
  final String merchantCity;

  @override
  String toString() =>
      'PixCodeInfo(pixKey: $pixKey, url: $url, '
      'description: $description, amount: $amount, txid: $txid, '
      'merchantName: $merchantName, merchantCity: $merchantCity)';
}

const int _maxChars = 512; // R1, instead of the 256 of C-NORM-8
const String _gui = 'br.gov.bcb.pix';
const String _noTxid = '***';
const int _maxTemplate = 99; // R16: a length has two digits

final RegExp _printable = RegExp(r'^[ -~]*$'); // R2
final RegExp _field = RegExp('^[0-9]{4}');
final RegExp _amount = RegExp(
  r'^(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?$',
); // R21, R22
final RegExp _amountForm = RegExp(
  r'^(?=.{1,13}$)[+-]?[0-9]+(?:\.[0-9]+)?$',
); // R21
final RegExp _crc = RegExp(r'^[0-9A-Fa-f]{4}$'); // R9

/// A field, what it must match when it is there, and the rule it breaks.
typedef _Check = (String, RegExp, String);

/// The root fields, in the order of the rules (R23 to R27).
final List<_Check> _rootChecks = [
  ('52', RegExp(r'^[0-9]{4}$'), 'pixCode.R23'),
  ('53', RegExp(r'^986$'), 'pixCode.R23'),
  ('58', RegExp(r'^BR$'), 'pixCode.R23'),
  ('59', RegExp(r'^.{1,25}$'), 'pixCode.R24'),
  ('60', RegExp(r'^.{1,15}$'), 'pixCode.R25'),
  ('61', RegExp('^.'), 'pixCode.R26'),
  ('01', RegExp(r'^.{2}$'), 'pixCode.R27'),
];

/// The fields of the Pix template (R14, R15, R17).
final List<_Check> _pixChecks = [
  ('01', RegExp(r'^.{1,77}$'), 'pixCode.R14'),
  ('02', RegExp(r'^.{1,72}$'), 'pixCode.R15'),
  ('25', RegExp(r'^(?![A-Za-z][A-Za-z0-9+.-]*://).{1,77}$'), 'pixCode.R17'),
];

/// Root fields that must be there (R7).
const List<String> _required = ['00', '52', '53', '58', '59', '60', '62', '63'];

/// The check of each input field of [build] (R15, R20, R24, R25, R33). A null
/// required field is R34, in its place in the order.
final RegExp _pixKeyRule = RegExp(r'^[!-~]{1,77}$');
final RegExp _merchantNameRule = RegExp(r'^.{1,25}$');
final RegExp _merchantCityRule = RegExp(r'^.{1,15}$');
final RegExp _txidRule = RegExp(r'^(?:\*{3}|[A-Za-z0-9]{1,25})$');
final RegExp _descriptionRule = RegExp(r'^.{1,72}$');

/// CRC-16/CCITT-FALSE of ASCII [text], as four upper-case hex digits (R9).
String _crc16(String text) {
  var crc = 0xFFFF;
  for (final c in text.codeUnits) {
    crc ^= c << 8;
    for (var bit = 0; bit < 8; bit++) {
      crc = (crc << 1) ^ (crc >= 0x8000 ? 0x11021 : 0);
    }
  }
  return crc.toRadixString(16).toUpperCase().padLeft(4, '0');
}

/// One field: ID, two-digit length, value (R3).
String _tlv(String id, String value) {
  return '$id${value.length.toString().padLeft(2, '0')}$value';
}

/// The fields of a payload or template by ID, in order. A repeated ID is there
/// twice.
typedef _Fields = List<(String, String)>;

/// The fields of [text], or null on a bad layout (R3).
_Fields? _fieldsOf(String text) {
  final fields = <(String, String)>[];
  var at = 0;
  while (at < text.length) {
    final start = at + 4;
    if (start > text.length || !_field.hasMatch(text.substring(at, start))) {
      return null;
    }
    final id = text.substring(at, at + 2);
    at = start + int.parse(text.substring(at + 2, start));
    if (at > text.length) return null;
    fields.add((id, text.substring(start, at)));
  }
  return fields;
}

Map<String, String> _byId(_Fields fields) => {
  for (final (id, value) in fields) id: value,
};

/// The rule an amount breaks, or null (R21 for the form, R22 for the number).
String? _amountRule(String amount) {
  if (_amount.hasMatch(amount)) return null;
  return _amountForm.hasMatch(amount) ? 'pixCode.R22' : 'pixCode.R21';
}

/// The rule of the first field that is there and does not match, or null.
String? _firstMismatch(Map<String, String> fields, List<_Check> checks) {
  for (final (id, pattern, rule) in checks) {
    final value = fields[id];
    if (value != null && !pattern.hasMatch(value)) return rule;
  }
  return null;
}

/// A payload split into its root fields and templates, before the rules on
/// their values (R3, R4).
final class _Payload {
  new(this.fields, this.nested)
    : root = _byId(fields),
      sub = _byId(nested['62'] ?? const []);

  final _Fields fields;

  /// Templates 26 to 51 and 62, by root ID.
  final Map<String, _Fields> nested;
  final Map<String, String> root;

  /// Template 62.
  final Map<String, String> sub;

  /// Templates 26 to 51.
  late final List<Map<String, String>> templates = [
    for (final e in nested.entries)
      if (e.key != '62') _byId(e.value),
  ];

  /// The Pix templates among [templates] (R11).
  late final List<Map<String, String>> pix = [
    for (final t in templates)
      if (t['00']?.toLowerCase() == _gui) t,
  ];

  /// The first rule broken, in order (R5 to R27, R35), or null.
  String? get brokenRule =>
      _structureRule ?? _pixRule ?? _valuesRule ?? _repeatedRule;

  /// R5 to R10.
  String? get _structureRule {
    if (root.length != fields.length) return 'pixCode.R5';
    if ((root['00'] ?? '01') != '01') return 'pixCode.R6';
    if (!_required.every(root.containsKey) || !sub.containsKey('05')) {
      return 'pixCode.R7';
    }
    if (fields.last.$1 != '63') return 'pixCode.R8';
    final crc = root['63']!;
    if (!_crc.hasMatch(crc)) return 'pixCode.R9';
    return crc == crc.toUpperCase() ? null : 'pixCode.R10';
  }

  /// R11 to R17.
  String? get _pixRule {
    if (pix.isEmpty || !templates.every((t) => t.containsKey('00'))) {
      return 'pixCode.R11';
    }
    if (pix.length > 1) return 'pixCode.R12';
    if (!pix.single.containsKey('01') && !pix.single.containsKey('25')) {
      return 'pixCode.R13';
    }
    return _firstMismatch(pix.single, _pixChecks);
  }

  /// R18 to R27.
  String? get _valuesRule {
    if (sub['05']!.isEmpty || root['62']!.length > 29) return 'pixCode.R18';
    final amount = root['54'];
    return (amount == null ? null : _amountRule(amount)) ??
        _firstMismatch(root, _rootChecks);
  }

  /// R35: no ID twice in a template.
  String? get _repeatedRule =>
      nested.values.every((t) => _byId(t).length == t.length)
      ? null
      : 'pixCode.R35';
}

/// The payload of [value] when its layout is right, else the rule it breaks (R1
/// to R4).
(_Payload?, String?) _split(String value) {
  final text = trim(value);
  if (text.runes.length > _maxChars) return (null, 'pixCode.R1');
  if (!_printable.hasMatch(text)) return (null, 'pixCode.R2');
  final fields = _fieldsOf(text);
  if (fields == null) return (null, 'pixCode.R3');
  final nested = <String, _Fields>{};
  for (final (id, part) in fields) {
    final arrangement = id.compareTo('26') >= 0 && id.compareTo('51') <= 0;
    if (!arrangement && id != '62') continue;
    final template = _fieldsOf(part);
    if (template == null) return (null, 'pixCode.R4');
    nested[id] = template;
  }
  return (_Payload(fields, nested), null);
}

/// What [value] says, or the first rule of its shape that fails.
(PixCodeInfo?, String?) _read(String value) {
  final (payload, layoutRule) = _split(value);
  final rule = payload == null ? layoutRule : payload.brokenRule;
  if (payload == null || rule != null) return (null, rule);
  final pix = payload.pix.single;
  final root = payload.root;
  return (
    PixCodeInfo(
      pixKey: pix['01'],
      url: pix['25'],
      description: pix['02'],
      amount: root['54'],
      txid: payload.sub['05']!,
      merchantName: root['59']!,
      merchantCity: root['60']!,
    ),
    null,
  );
}

/// Whether the last four characters are the CRC of the rest (R9).
bool _crcOk(String value) {
  final text = trim(value);
  final end = text.length - 4;
  return _crc16(text.substring(0, end)) == text.substring(end);
}

/// `field` of [build] breaks [rule].
BrasilInterfaceException _badField(String field, String rule) =>
    badArgument('pixCode.build', field, rule, 'bad $field');

/// Whether [value] is a Pix code whose CRC matches. Never throws for a bad
/// value.
bool isValid(String value) => _read(value).$1 != null && _crcOk(value);

/// The fields of a valid Pix code. Throws `invalid_input` for a bad shape and
/// `invalid_check_digit` when the CRC does not match (C-SIG-6).
PixCodeInfo getInfo(String value) {
  const fn = 'pixCode.getInfo';
  final (info, rule) = _read(value);
  if (info == null) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value is not a Pix code',
      rule: rule!,
    );
  }
  if (!_crcOk(value)) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidCheckDigit,
      fn,
      '$fn: the CRC does not match',
      rule: 'pixCode.R9',
    );
  }
  return info;
}

/// The rule a printed text of [build] breaks, or null: R2, then its own.
String? _printedRule(String value, RegExp pattern, String rule) {
  if (!_printable.hasMatch(value)) return 'pixCode.R2';
  return pattern.hasMatch(value) ? null : rule;
}

/// Every input field keeps its rule (R34). Nothing is trimmed or cut.
void _checkFields(PixCodeInput f) {
  final pixKey = f.pixKey;
  final merchantName = f.merchantName;
  final merchantCity = f.merchantCity;
  final amount = f.amount;
  final txid = f.txid;
  final description = f.description;
  final broken = <(String, String?)>[
    (
      'pixKey',
      pixKey == null
          ? 'pixCode.R34'
          : (_pixKeyRule.hasMatch(pixKey) ? null : 'pixCode.R33'),
    ),
    (
      'merchantName',
      merchantName == null
          ? 'pixCode.R34'
          : _printedRule(merchantName, _merchantNameRule, 'pixCode.R24'),
    ),
    (
      'merchantCity',
      merchantCity == null
          ? 'pixCode.R34'
          : _printedRule(merchantCity, _merchantCityRule, 'pixCode.R25'),
    ),
    if (amount != null) ('amount', _amountRule(amount)),
    if (txid != null) ('txid', _txidRule.hasMatch(txid) ? null : 'pixCode.R20'),
    if (description != null)
      (
        'description',
        _printedRule(description, _descriptionRule, 'pixCode.R15'),
      ),
  ];
  for (final (field, rule) in broken) {
    if (rule != null) throw _badField(field, rule);
  }
}

/// A static Pix code for [fields] (R31, R32). Throws `invalid_argument` for a
/// bad field (R34).
String build(PixCodeInput fields) {
  _checkFields(fields);
  final description = fields.description;
  final pix =
      _tlv('00', _gui) +
      _tlv('01', fields.pixKey!) +
      (description == null ? '' : _tlv('02', description));
  if (pix.length > _maxTemplate) {
    throw _badField('description', 'pixCode.R16');
  }
  final amount = fields.amount;
  final body = [
    _tlv('00', '01'),
    _tlv('26', pix),
    _tlv('52', '0000'),
    _tlv('53', '986'),
    if (amount != null) _tlv('54', amount),
    _tlv('58', 'BR'),
    _tlv('59', fields.merchantName!),
    _tlv('60', fields.merchantCity!),
    _tlv('62', _tlv('05', fields.txid ?? _noTxid)),
    '6304',
  ].join();
  return body + _crc16(body);
}
