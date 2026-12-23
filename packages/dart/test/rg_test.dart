import 'package:brasil_interface/rg.dart' as rg;
import 'package:test/test.dart';

Matcher _error(rg.ErrorKind kind, String rule) => throwsA(
  isA<rg.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('rg.')),
);

void main() {
  test('checks the SP check character, with X and 0 (R2, R3)', () {
    expect(rg.isValid('12.030.001-1', 'SP'), isTrue);
    expect(rg.isValid('120300011', 'SP'), isTrue);
    expect(rg.isValid(' 12 030 001 1 ', 'SP'), isTrue);
    expect(rg.isValid('00000005X', 'SP'), isTrue);
    expect(rg.isValid('00000005x', 'SP'), isTrue);
    expect(rg.isValid('000000000', 'SP'), isTrue);
    expect(rg.isValid('120300012', 'SP'), isFalse);
    expect(rg.isValid('00000005Y', 'SP'), isFalse);
    expect(rg.isValid('1203000X1', 'SP'), isFalse);
    expect(rg.isValid('12.030.001', 'SP'), isFalse);
  });

  test('checks the RJ check digit (R4, R5)', () {
    expect(rg.isValid('27998111', 'RJ'), isTrue);
    expect(rg.isValid('2.799.811-1', 'RJ'), isTrue);
    expect(rg.isValid('27998112', 'RJ'), isFalse);
    expect(rg.isValid('2799811', 'RJ'), isFalse);
    expect(rg.isValid('A7998111', 'RJ'), isFalse);
  });

  test('accepts MG with or without its M, and checks the digits (R6, R7)', () {
    expect(rg.isValid('M27998111', 'MG'), isTrue);
    expect(rg.isValid('27998111', 'MG'), isTrue);
    expect(rg.isValid('m27998111', 'MG'), isTrue);
    expect(rg.isValid('M27998112', 'MG'), isFalse);
    expect(rg.isValid('M2799811', 'MG'), isFalse);
    expect(rg.isValid('X27998111', 'MG'), isFalse);
  });

  test('checks only the shape of other UFs when checkDigit is false (R8)', () {
    expect(rg.isValid('1234567890', 'RS', checkDigit: false), isTrue);
    expect(rg.isValid('ab-12', 'RS', checkDigit: false), isTrue);
    expect(rg.isValid('', 'RS', checkDigit: false), isFalse);
    expect(rg.isValid('AB/12', 'RS', checkDigit: false), isFalse);
  });

  test('raises unsupported for a check digit in another UF (R9)', () {
    expect(
      () => rg.isValid('1234567890', 'RS'),
      _error(rg.ErrorKind.unsupported, 'rg.R9'),
    );
    expect(
      () => rg.isValid('', 'RS'),
      _error(rg.ErrorKind.unsupported, 'rg.R9'),
    );
  });

  test(
    'checks the check digit by default, and not when checkDigit is false',
    () {
      expect(rg.isValid('120300010', 'SP'), isFalse);
      expect(rg.isValid('120300010', 'SP', checkDigit: false), isTrue);
      expect(rg.isValid('12.030.001', 'SP', checkDigit: false), isFalse);
    },
  );

  test('folds and trims the UF, and rejects an unknown UF (R1)', () {
    expect(rg.isValid('120300011', ' sp '), isTrue);
    expect(
      () => rg.isValid('120300011', 'XX'),
      _error(rg.ErrorKind.invalidArgument, 'C-NORM-9'),
    );
    expect(
      () => rg.isValid('120300011', ''),
      _error(rg.ErrorKind.invalidArgument, 'C-NORM-9'),
    );
    expect(
      () => rg.format('120300011', 'S P'),
      _error(rg.ErrorKind.invalidArgument, 'C-NORM-9'),
    );
  });

  test('returns false, not an error, for a value over 256 code points', () {
    expect(rg.isValid('0' * 257, 'SP'), isFalse);
    expect(rg.isValid('0' * 257, 'RS', checkDigit: false), isFalse);
  });

  test('formats SP and RJ with their mask, and the other UFs as they are', () {
    expect(rg.format('120300011', 'SP'), '12.030.001-1');
    expect(rg.format(' 12 030 001 1 ', 'sp'), '12.030.001-1');
    expect(rg.format('00000005x', 'SP'), '00.000.005-X');
    expect(rg.format('27998111', 'RJ'), '2.799.811-1');
    expect(rg.format('27998111', 'MG'), 'M27998111');
    expect(rg.format('m27998111', 'MG'), 'M27998111');
    expect(rg.format('ab-12', 'RS'), 'AB12');
  });

  test('format names the rule of the UF that fails (R2, R4, R6, R8)', () {
    expect(
      () => rg.format('1203000', 'SP'),
      _error(rg.ErrorKind.invalidInput, 'rg.R2'),
    );
    expect(
      () => rg.format('120300/11', 'SP'),
      _error(rg.ErrorKind.invalidInput, 'rg.R2'),
    );
    expect(
      () => rg.format('0' * 257, 'SP'),
      _error(rg.ErrorKind.invalidInput, 'rg.R2'),
    );
    expect(
      () => rg.format('A7998111', 'RJ'),
      _error(rg.ErrorKind.invalidInput, 'rg.R4'),
    );
    expect(
      () => rg.format('X27998111', 'MG'),
      _error(rg.ErrorKind.invalidInput, 'rg.R6'),
    );
    expect(
      () => rg.format('A/B', 'RS'),
      _error(rg.ErrorKind.invalidInput, 'rg.R8'),
    );
    expect(
      () => rg.format('', 'RS'),
      _error(rg.ErrorKind.invalidInput, 'rg.R8'),
    );
  });

  test('parse returns the canonical value, with M for MG', () {
    expect(rg.parse('12.030.001-1', 'SP'), '120300011');
    expect(rg.parse('2.799.811-1', 'RJ'), '27998111');
    expect(rg.parse('27998111', 'MG'), 'M27998111');
    expect(rg.parse('ab-12', 'RS'), 'AB12');
    expect(
      () => rg.parse('2799811', 'RJ'),
      _error(rg.ErrorKind.invalidInput, 'rg.R4'),
    );
    expect(
      () => rg.parse('27998111', 'XX'),
      _error(rg.ErrorKind.invalidArgument, 'C-NORM-9'),
    );
  });

  test('generates SP, RJ or MG at random when no UF is given (R10)', () {
    final shapes = <String>{};
    for (var i = 0; i < 300; i++) {
      final v = rg.generate();
      expect(v, matches(RegExp(r'^([0-9]{8}[0-9X]|[0-9]{8}|M[0-9]{8})$')));
      shapes.add(v.startsWith('M') ? 'MG' : (v.length == 9 ? 'SP' : 'RJ'));
      expect(
        rg.isValid(v, 'SP') || rg.isValid(v, 'RJ') || rg.isValid(v, 'MG'),
        isTrue,
      );
    }
    expect(shapes, {'SP', 'RJ', 'MG'});
  });

  test('generates a value of the given UF that passes isValid (R10)', () {
    for (var i = 0; i < 50; i++) {
      expect(rg.isValid(rg.generate(uf: 'SP'), 'SP'), isTrue);
      expect(rg.isValid(rg.generate(uf: ' rj '), 'RJ'), isTrue);
      expect(rg.isValid(rg.generate(uf: 'MG'), 'MG'), isTrue);
    }
  });

  test('generates the mask for SP and RJ only when formatted', () {
    expect(
      rg.generate(uf: 'SP', formatted: true),
      matches(RegExp(r'^[0-9]{2}\.[0-9]{3}\.[0-9]{3}-[0-9X]$')),
    );
    expect(
      rg.generate(uf: 'RJ', formatted: true),
      matches(RegExp(r'^[0-9]\.[0-9]{3}\.[0-9]{3}-[0-9]$')),
    );
    expect(rg.generate(uf: 'SP'), matches(RegExp(r'^[0-9]{8}[0-9X]$')));
    expect(
      rg.generate(uf: 'MG', formatted: true),
      matches(RegExp(r'^M[0-9]{8}$')),
    );
  });

  test('generate raises unsupported for another UF, and invalid_argument '
      'for an unknown one', () {
    expect(
      () => rg.generate(uf: 'RS'),
      _error(rg.ErrorKind.unsupported, 'rg.R10'),
    );
    expect(
      () => rg.generate(uf: 'XX'),
      _error(rg.ErrorKind.invalidArgument, 'C-NORM-9'),
    );
  });
}
