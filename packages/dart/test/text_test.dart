import 'package:brasil_interface/text.dart' as text;
import 'package:test/test.dart';

Matcher _error(text.ErrorKind kind, String rule) => throwsA(
  isA<text.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule),
);

void main() {
  test('capitalize upper-cases only the first letter', () {
    expect(text.capitalize('josé da silva'), 'José da silva');
    expect(text.capitalize('ação'), 'Ação');
    expect(text.capitalize('ü'), 'Ü');
    expect(text.capitalize(''), '');
  });

  test('capitalize never uses locale rules and does not trim', () {
    expect(text.capitalize('\u0131sso'), '\u0131sso');
    expect(text.capitalize('ßa'), 'ßa');
    expect(text.capitalize('  abc'), '  abc');
    expect(text.capitalize('😀abc'), '😀abc');
  });

  test('removeAccents folds the table letters only', () {
    expect(text.removeAccents('ação'), 'acao');
    expect(text.removeAccents('ÇÉÍÓÚ'), 'CEIOU');
    expect(text.removeAccents('ÀÂÃÄÊÔÕÜ'), 'AAAAEOOU');
    expect(text.removeAccents('ñ ß \u0131'), 'ñ ß \u0131');
  });

  test('a lone surrogate is invalid_input, a pair is text (C-NORM-1)', () {
    expect(
      () => text.capitalize('\uD800a'),
      _error(text.ErrorKind.invalidInput, 'text.R5'),
    );
    expect(
      () => text.removeAccents('a\uDC00'),
      _error(text.ErrorKind.invalidInput, 'text.R5'),
    );
    expect(text.capitalize('\u{1F600}'), '\u{1F600}');
  });

  test('the cap counts code points, so 256 pass and 257 fail (R5)', () {
    expect(text.removeAccents('😀' * 256).runes.length, 256);
    expect(
      () => text.capitalize('😀' * 257),
      _error(text.ErrorKind.invalidInput, 'text.R5'),
    );
    expect(
      () => text.removeAccents('a' * 257),
      _error(text.ErrorKind.invalidInput, 'text.R5'),
    );
  });
}
