/// Reading a reply body: one object, its fields as text, numbers and lists, and
/// the lists of such objects. A field that is missing or of the wrong type is
/// `upstream` (C-ERR-2).
library;

import 'package:brasil_interface_apis/src/http.dart';

const int _maxSafe = 9007199254740991;
final RegExp _digits = RegExp(r'^[0-9]+$');
final RegExp _decimal = RegExp(r'^-?[0-9]+(?:\.[0-9]+)?$');

/// One object of a reply. Its fields are read for the function that owns it.
final class Item {
  /// Reads [value], which must be an object. [_numberKey] is the key that marks
  /// a number as text in this reply, or null for none.
  new(this._fn, Object? value, [this._numberKey])
    : _fields = _mapOf(_fn, value);

  final String _fn;
  final String? _numberKey;
  final Map<String, Object?> _fields;

  /// The object at [name].
  Item item(String name) => Item(_fn, _fields[name], _numberKey);

  /// The text at [name].
  String text(String name) => _textOf(_fn, _fields[name]);

  /// The text at [name] as exactly [count] digits, once the characters of
  /// [drop] are removed; otherwise `upstream` (brasilApi.R4, R12, R14).
  String digits(String name, int count, {String drop = ''}) {
    final value = text(name).replaceAll(drop, '');
    if (value.length != count || !_digits.hasMatch(value)) throw mismatch(_fn);
    return value;
  }

  /// The text at [name], or null when the reply sends null. A key the reply
  /// does not send is `upstream` (C-ERR-2).
  String? optText(String name) {
    _present(name);
    final value = _fields[name];
    return value == null ? null : _textOf(_fn, value);
  }

  /// The texts of the list at [name].
  List<String> texts(String name) => [
    for (final t in _arrayOf(_fn, _fields[name])) _textOf(_fn, t),
  ];

  /// The items of the list at [name], not read yet.
  List<Object?> array(String name) => _arrayOf(_fn, _fields[name]);

  /// The number at [name] in short decimal form, with no exponent: `13.75`, and
  /// `13` for
  /// `13.0` (brasilApi.R18). The digits are the ones the reply sends.
  String decimal(String name) {
    final text = _numberText(_fields[name], _numberKey);
    if (text == null || !_decimal.hasMatch(text)) throw mismatch(_fn);
    return text.contains('.') ? _shortDecimal(text) : text;
  }

  /// The whole number at [name], or null when the reply sends null. A key the
  /// reply does not send is `upstream` (C-ERR-2).
  int? optInt(String name) {
    _present(name);
    final value = _fields[name];
    return value == null ? null : _intOf(_fn, value);
  }

  /// The text at [name], or null when the reply sends null. A key the reply
  /// does not send is `upstream` (bcbFocus.R3).
  String? textOrNull(String name) => optText(name);

  /// The decimal at [name], or null when the reply sends null. A key the reply
  /// does not send is `upstream` (bcbFocus.R3).
  String? decimalOrNull(String name) {
    _present(name);
    return _fields[name] == null ? null : decimal(name);
  }

  /// The count at [name]: a whole number from 0 to 2^53 - 1, from its decimal
  /// text (so `118.0` is 118), or null when the reply sends null. A key the
  /// reply does not send is `upstream` (bcbFocus.R3).
  int? wholeOrNull(String name) {
    _present(name);
    if (_fields[name] == null) return null;
    final text = decimal(name);
    if (!_digits.hasMatch(text) ||
        text.length > 16 ||
        int.parse(text) > _maxSafe) {
      throw mismatch(_fn);
    }
    return int.parse(text);
  }

  /// The whole number at [name], which must be there (bcbFocus.R3).
  int whole(String name) => wholeOrNull(name) ?? (throw mismatch(_fn));

  void _present(String name) {
    if (!_fields.containsKey(name)) throw mismatch(_fn);
  }

  /// The `id`, as text. The API writes it as a number or as text.
  String id() {
    final value = _fields['id'];
    if (value is num && value.abs() <= _maxSafe && value == value.truncate()) {
      return '${value.toInt()}';
    }
    return _textOf(_fn, value);
  }
}

/// A decimal with a point, without its trailing zeros and then its point:
/// `13.50` is `13.5`, `13.0` is `13`.
String _shortDecimal(String text) {
  var end = text.length;
  while (end > 0 && text[end - 1] == '0') {
    end--;
  }
  final trimmed = text.substring(0, end);
  return trimmed.endsWith('.')
      ? trimmed.substring(0, trimmed.length - 1)
      : trimmed;
}

/// The text of a number that keeps its text (numbersAsText), or null for any
/// other value. Only an object whose one key is [key], with a string, is one.
String? _numberText(Object? value, String? key) {
  if (key == null || value is! Map<String, Object?> || value.length != 1) {
    return null;
  }
  final text = value[key];
  return text is String ? text : null;
}

Map<String, Object?> _mapOf(String fn, Object? value) {
  if (value is Map<String, Object?>) return value;
  throw mismatch(fn);
}

String _textOf(String fn, Object? value) {
  if (value is String) return value;
  throw mismatch(fn);
}

int _intOf(String fn, Object value) {
  if (value is num && value.abs() <= _maxSafe && value == value.truncate()) {
    return value.toInt();
  }
  throw mismatch(fn);
}

List<Object?> _arrayOf(String fn, Object? value) {
  if (value is List<Object?>) return value;
  throw mismatch(fn);
}

/// Each item of a list reply, read by [read]. A body that is not a list is
/// `upstream`.
List<T> listOf<T>(
  String fn,
  Object? body,
  T Function(Item) read, {
  String? numberKey,
}) => [for (final item in _arrayOf(fn, body)) read(Item(fn, item, numberKey))];

/// The record of a 2xx reply, or null for a 404 reply (C-NULL-1). Any other
/// status raises. [refusal] names the field a 400 refuses (brasilApi.R2).
Future<T?> recordOr404<T>(
  Client c,
  String path,
  T Function(Item) read, {
  Refusal? refusal,
}) async {
  final reply = await get(c, path, refusal: refusal);
  return reply.status == 404 ? null : read(Item(c.fn, jsonOf(reply.text)));
}
