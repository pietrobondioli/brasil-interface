import 'package:brasil_interface/passport.dart' as passport;
import 'package:brasil_interface/src/respond.dart';
import 'package:test/test.dart';

Matcher _error(passport.ErrorKind kind, String rule) => throwsA(
  isA<passport.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('passport.')),
);

void main() {
  test('isValid accepts two letters and six digits, any case and spacing', () {
    expect(passport.isValid('CS265436'), isTrue);
    expect(passport.isValid('fh123456'), isTrue);
    expect(passport.isValid('FH 123456'), isTrue);
    expect(passport.isValid('OO000000'), isTrue);
    expect(passport.isValid('FH123457'), isTrue);
  });

  test('isValid rejects a wrong length, a bad letter and a bad digit', () {
    for (final value in [
      '',
      'FH12345',
      'FH12345A',
      'AB-123456',
      'F1234567',
      '1H123456',
      'ÉH123456',
    ]) {
      expect(passport.isValid(value), isFalse, reason: value);
    }
  });

  test('format and parse give the 8-character canonical form', () {
    expect(passport.format('FH 123456'), 'FH123456');
    expect(passport.format('fh123456'), 'FH123456');
    expect(passport.parse('AB 123456'), 'AB123456');
  });

  test('a wrong length or a digit in a letter place is an invalid_input', () {
    expect(
      () => passport.format('FH12345'),
      _error(passport.ErrorKind.invalidInput, 'passport.R1'),
    );
    expect(
      () => passport.format(''),
      _error(passport.ErrorKind.invalidInput, 'passport.R1'),
    );
    expect(
      () => passport.parse('FH12345A'),
      _error(passport.ErrorKind.invalidInput, 'passport.R1'),
    );
    expect(
      () => passport.parse('1H123456'),
      _error(passport.ErrorKind.invalidInput, 'passport.R2'),
    );
    expect(
      () => passport.parse('ÉH123456'),
      _error(passport.ErrorKind.invalidInput, 'passport.R2'),
    );
    expect(
      () => passport.parse('F123456'),
      _error(passport.ErrorKind.invalidInput, 'passport.R1'),
    );
    expect(
      () => passport.parse('1H1\r3456'),
      _error(passport.ErrorKind.invalidInput, 'passport.R1'),
    );
    expect(
      () => passport.parse('AB-123456'),
      _error(passport.ErrorKind.invalidInput, 'passport.R1'),
    );
    expect(
      () => passport.parse('A-123456'),
      _error(passport.ErrorKind.invalidInput, 'passport.R2'),
    );
    expect(
      () => passport.parse('F\n123456'),
      _error(passport.ErrorKind.invalidInput, 'passport.R2'),
    );
  });

  test('the eval adapter answers passport.generate with a valid number', () {
    final reply = respond('{"fn":"passport.generate","args":[]}');
    expect(passport.isValid(reply['returns']! as String), isTrue);
  });

  test('generate gives two letters and six digits that pass isValid', () {
    final pattern = RegExp(r'^[A-Z]{2}[0-9]{6}$');
    for (var i = 0; i < 200; i++) {
      final value = passport.generate();
      expect(pattern.hasMatch(value), isTrue, reason: value);
      expect(passport.isValid(value), isTrue, reason: value);
    }
  });
}
