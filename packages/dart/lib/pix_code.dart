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
  final String pixKey;

  /// The merchant name (59): 1 to 25 printable characters.
  final String merchantName;

  /// The merchant city (60): 1 to 15 printable characters.
  final String merchantCity;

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

final RegExp _printable = RegExp(r'^[ -~]+$'); // R2
final RegExp _field = RegExp('^[0-9]{4}');
final RegExp _amount = RegExp(
  r'^(?=.{1,13}$)(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?$',
); // R21, R22

/// What each root field must match when it is there (R6, R8, R10, R23 to R27).
final Map<String, RegExp> _root = {
  '00': RegExp(r'^01$'),
  '01': RegExp(r'^.{2}$'),
  '52': RegExp(r'^[0-9]{4}$'),
  '53': RegExp(r'^986$'),
  '54': _amount,
  '58': RegExp(r'^BR$'),
  '59': RegExp(r'^.{1,25}$'),
  '60': RegExp(r'^.{1,15}$'),
  '61': RegExp('^.'),
  '62': RegExp(r'^.{0,29}$'),
  '63': RegExp(r'^[0-9A-F]{4}$'),
};

/// Root fields that must be there. 63 is read apart, being last (R7).
const List<String> _required = ['00', '52', '53', '58', '59', '60', '62'];

/// What each field of the Pix template must match (R14, R15, R17).
final Map<String, RegExp> _pix = {
  '01': RegExp(r'^.{1,77}$'),
  '02': RegExp(r'^.{1,72}$'),
  '25': RegExp(r'^(?![A-Za-z][A-Za-z0-9+.-]*://).{1,77}$'),
};

/// The check of each input field of [build] (R20 to R22, R24, R25, R33, R34).
final RegExp _pixKeyRule = RegExp(r'^[!-~]{1,77}$');
final RegExp _merchantNameRule = RegExp(r'^[ -~]{1,25}$');
final RegExp _merchantCityRule = RegExp(r'^[ -~]{1,15}$');
final RegExp _txidRule = RegExp(r'^(?:\*{3}|[A-Za-z0-9]{1,25})$');
final RegExp _descriptionRule = RegExp(r'^[ -~]{1,72}$');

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

/// The fields of a payload or template by ID, in order. Null on a bad layout
/// or a repeated ID.
Map<String, String>? _fieldsOf(String text) {
  final fields = <String, String>{};
  var at = 0;
  while (at < text.length) {
    final start = at + 4;
    if (start > text.length || !_field.hasMatch(text.substring(at, start))) {
      return null;
    }
    final id = text.substring(at, at + 2);
    at = start + int.parse(text.substring(at + 2, start));
    if (at > text.length || fields.containsKey(id)) return null;
    fields[id] = text.substring(start, at);
  }
  return fields;
}

/// Every field [rules] names matches it, when it is there.
bool _fieldsMatch(Map<String, String> fields, Map<String, RegExp> rules) {
  return rules.entries.every((e) {
    final value = fields[e.key];
    return value == null || e.value.hasMatch(value);
  });
}

/// The one Pix template among fields 26 to 51 (R11, R12), or null.
Map<String, String>? _pixTemplate(Map<String, String> root) {
  final templates = [
    for (final e in root.entries)
      if (e.key.compareTo('26') >= 0 && e.key.compareTo('51') <= 0)
        _fieldsOf(e.value),
  ];
  if (templates.any((t) => t?['00'] == null)) return null;
  final pix = templates.where((t) => t?['00']?.toLowerCase() == _gui).toList();
  return pix.length == 1 ? pix.single : null;
}

/// A payload that passed every shape rule, with whether its CRC matches (R30).
({PixCodeInfo info, bool crcOk})? _read(String value) {
  final text = trim(value);
  if (text.length > _maxChars || !_printable.hasMatch(text)) return null;
  final root = _fieldsOf(text);
  if (root == null ||
      root.keys.last != '63' ||
      _required.any((id) => !root.containsKey(id)) ||
      !_fieldsMatch(root, _root)) {
    return null;
  }
  final txid = _fieldsOf(root['62']!)?['05'];
  final pix = _pixTemplate(root);
  if (txid == null ||
      txid.isEmpty ||
      pix == null ||
      !(pix.containsKey('01') || pix.containsKey('25')) ||
      !_fieldsMatch(pix, _pix)) {
    return null;
  }
  final crc = text.substring(text.length - 4);
  return (
    info: PixCodeInfo(
      pixKey: pix['01'],
      url: pix['25'],
      description: pix['02'],
      amount: root['54'],
      txid: txid,
      merchantName: root['59']!,
      merchantCity: root['60']!,
    ),
    crcOk: _crc16(text.substring(0, text.length - 4)) == crc,
  );
}

/// `field` of [build] is wrong (R34).
BrasilInterfaceException _badField(String field) =>
    badArgument('pixCode.build', field, 'pixCode.R34', 'bad $field');

/// Whether [value] is a Pix code whose CRC matches. Never throws for a bad
/// value.
bool isValid(String value) => _read(value)?.crcOk ?? false;

/// The fields of a valid Pix code. Throws `invalid_input` for a bad shape and
/// `invalid_check_digit` when the CRC does not match (C-SIG-6).
PixCodeInfo getInfo(String value) {
  const fn = 'pixCode.getInfo';
  final reading = _read(value);
  if (reading == null) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value is not a Pix code',
      rule: 'pixCode.R3',
    );
  }
  if (!reading.crcOk) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidCheckDigit,
      fn,
      '$fn: the CRC does not match',
      rule: 'pixCode.R30',
    );
  }
  return reading.info;
}

/// Every input field keeps its rule (R34). Nothing is trimmed or cut.
void _checkFields(PixCodeInput f) {
  if (!_pixKeyRule.hasMatch(f.pixKey)) throw _badField('pixKey');
  if (!_merchantNameRule.hasMatch(f.merchantName)) {
    throw _badField('merchantName');
  }
  if (!_merchantCityRule.hasMatch(f.merchantCity)) {
    throw _badField('merchantCity');
  }
  final amount = f.amount;
  if (amount != null && !_amount.hasMatch(amount)) throw _badField('amount');
  final txid = f.txid;
  if (txid != null && !_txidRule.hasMatch(txid)) throw _badField('txid');
  final description = f.description;
  if (description != null && !_descriptionRule.hasMatch(description)) {
    throw _badField('description');
  }
}

/// A static Pix code for [fields] (R31, R32). Throws `invalid_argument` for a
/// bad field (R34).
String build(PixCodeInput fields) {
  _checkFields(fields);
  final description = fields.description;
  final pix =
      _tlv('00', _gui) +
      _tlv('01', fields.pixKey) +
      (description == null ? '' : _tlv('02', description));
  if (pix.length > _maxTemplate) throw _badField('description');
  final amount = fields.amount;
  final body = [
    _tlv('00', '01'),
    _tlv('26', pix),
    _tlv('52', '0000'),
    _tlv('53', '986'),
    if (amount != null) _tlv('54', amount),
    _tlv('58', 'BR'),
    _tlv('59', fields.merchantName),
    _tlv('60', fields.merchantCity),
    _tlv('62', _tlv('05', fields.txid ?? _noTxid)),
    '6304',
  ].join();
  return body + _crc16(body);
}
