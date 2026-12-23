/// Currency: an amount as text (`1234.56`), exact, never a float. Formats it
/// as `R$ 1.234,56` or writes it in Portuguese words.
///
/// Import with a prefix:
/// `import 'package:brasil_interface/currency.dart' as currency;`
library;

import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// The spelling of 14 in words (currency.R13).
enum Fourteen {
  /// The default spelling.
  quatorze,

  /// The other spelling, as the cheque model has it.
  catorze,
}

const int _maxDigits = 12; // R16: below one trillion
const List<String> _units = [
  '', 'um', 'dois', 'três', 'quatro', 'cinco', 'seis', 'sete', 'oito', //
  'nove', 'dez', 'onze', 'doze', 'treze', '', 'quinze', 'dezesseis', //
  'dezessete', 'dezoito', 'dezenove', //
];
const List<String> _tens = [
  '', '', 'vinte', 'trinta', 'quarenta', 'cinquenta', 'sessenta', 'setenta', //
  'oitenta', 'noventa', //
];
const List<String> _hundreds = [
  '', 'cento', 'duzentos', 'trezentos', 'quatrocentos', 'quinhentos', //
  'seiscentos', 'setecentos', 'oitocentos', 'novecentos', //
];

/// One of each class of three digits, highest first: the word for 1 and the
/// word for any other count.
const List<(String, String)> _classes = [
  ('um bilhão', ' bilhões'),
  ('um milhão', ' milhões'),
  ('mil', ' mil'),
  ('um', ''),
];

final RegExp _amount = RegExp(
  r'^0*(?<whole>[0-9]+)(?:\.(?<cents>[0-9]{1,2}))?$',
);
final RegExp _display = RegExp(
  r'^(?:R\$ )?(?<whole>[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+),(?<cents>[0-9]{2})$',
);
final RegExp _grouped = RegExp(r'^(?:R\$ )?[0-9.]+,[0-9]{2}$');
final RegExp _leadingZeros = RegExp('^0+(?=[0-9])');

/// The integer part and the two centavo digits of [value] (R1, R2, R19).
/// Throws `invalid_input` for anything else.
({String whole, String cents}) _amountOf(String fn, String value) {
  final match = _amount.firstMatch(bounded(value) ?? '');
  if (match == null) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value is not an amount like 1234.5',
      rule: 'currency.R1',
    );
  }
  return (
    whole: match.namedGroup('whole')!,
    cents: (match.namedGroup('cents') ?? '').padRight(2, '0'),
  );
}

/// 1 to 999 in words; [fourteen] is the word for 14 (R9 to R11, R13).
String _smallWords(int n, String fourteen) {
  if (n == 100) return 'cem';
  final words = <String>[];
  if (n >= 100) words.add(_hundreds[n ~/ 100]);
  final rest = n % 100;
  if (rest == 14) {
    words.add(fourteen);
  } else if (rest >= 20) {
    words
      ..add(_tens[rest ~/ 10])
      ..add(_units[rest % 10]);
  } else {
    words.add(_units[rest]);
  }
  return words.where((w) => w.isNotEmpty).join(' e ');
}

/// The integer part in words, from 1 (R9 to R12).
String _wholeWords(String whole, String fourteen) {
  final padded = whole.padLeft(_maxDigits, '0');
  var words = '';
  for (var i = 0; i < _classes.length; i++) {
    final (one, many) = _classes[i];
    final end = 3 * i + 3;
    final n = int.parse(padded.substring(end - 3, end));
    if (n > 0) {
      final isLast = !padded.substring(end).contains(RegExp('[1-9]'));
      final joiner = isLast && (n < 100 || n % 100 == 0) ? ' e ' : ' ';
      words += words.isEmpty ? '' : joiner;
      words += n == 1 ? one : '${_smallWords(n, fourteen)}$many';
    }
  }
  return padded.endsWith('000000') ? '$words de' : words;
}

/// [digits] with a `.` between each group of three, from the right.
String _thousands(String digits) {
  final out = StringBuffer();
  for (var i = 0; i < digits.length; i++) {
    if (i > 0 && (digits.length - i) % 3 == 0) out.write('.');
    out.write(digits[i]);
  }
  return out.toString();
}

/// The canonical form of a display amount: `R$ 1.234,56` is `1234.56`
/// (R20 to R23). Throws `invalid_input` for any other text (R20), for dots that
/// are not in groups of three (R21), for a sign or a value over 256 code points
/// (R23).
String parse(String value) {
  const fn = 'currency.parse';
  final s = bounded(value);
  if (s == null) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value is over 256 code points',
      rule: 'currency.R23',
    );
  }
  final match = _display.firstMatch(s);
  if (match == null) {
    var rule = 'currency.R20';
    if (_grouped.hasMatch(s)) rule = 'currency.R21';
    if (s.contains('-')) rule = 'currency.R23';
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value is not an amount like R\$ 1.234,56',
      rule: rule,
    );
  }
  final whole = match
      .namedGroup('whole')!
      .replaceAll('.', '')
      .replaceFirst(_leadingZeros, '');
  return '$whole.${match.namedGroup('cents')}';
}

/// [value] as `R$ 1.234,56` (currency.R3, R4). Raises `invalid_input` for a
/// bad amount.
String format(String value) {
  final (:whole, :cents) = _amountOf('currency.format', value);
  return 'R\$ ${_thousands(whole)},$cents';
}

/// [value] in Portuguese words: `mil e duzentos reais e cinquenta centavos`
/// (currency.R5 to R19). Raises `invalid_input` for a bad amount and
/// `out_of_range` at one trillion or more.
String convertToWords(String value, {Fourteen fourteen = Fourteen.quatorze}) {
  const fn = 'currency.convertToWords';
  final word = fourteen == Fourteen.catorze ? 'catorze' : 'quatorze';
  final (:whole, :cents) = _amountOf(fn, value);
  if (whole.length > _maxDigits) {
    throw const BrasilInterfaceException(
      ErrorKind.outOfRange,
      fn,
      '$fn: value is one trillion or more',
      rule: 'currency.R16',
    );
  }
  final parts = <String>[];
  if (whole != '0') {
    parts.add('${_wholeWords(whole, word)} ${whole == '1' ? 'real' : 'reais'}');
  }
  if (cents != '00') {
    final n = int.parse(cents);
    final unit = cents == '01' ? 'centavo' : 'centavos';
    parts.add('${_smallWords(n, word)} $unit');
  }
  return parts.isEmpty ? 'zero reais' : parts.join(' e ');
}
