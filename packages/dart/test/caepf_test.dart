import 'package:brasil_interface/caepf.dart' as caepf;
import 'package:test/test.dart';

Matcher _error(caepf.ErrorKind kind, String rule) => throwsA(
  isA<caepf.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('caepf.')),
);

void main() {
  test('accepts 14 digits with the mask, separators or none (R1, R2)', () {
    expect(caepf.isValid('12345678900100'), isTrue);
    expect(caepf.isValid('123.456.789/001-00'), isTrue);
    expect(caepf.isValid(' 123 456 789 001 00 '), isTrue);
  });

  test('checks both check digits (R4-R6)', () {
    expect(caepf.isValid('12345678900101'), isFalse);
    expect(caepf.isValid('12345678900110'), isFalse);
    expect(caepf.isValid('00000000000616'), isTrue);
    expect(caepf.isValid('00000000013011'), isTrue);
    expect(caepf.isValid('00000000021111'), isTrue);
  });

  test('rejects a wrong length, a letter, a symbol and full-width digits', () {
    expect(caepf.isValid('1234567890010'), isFalse);
    expect(caepf.isValid('123456789001000'), isFalse);
    expect(caepf.isValid('1234567890010A'), isFalse);
    expect(caepf.isValid('123_456_789_001_00'), isFalse);
    expect(caepf.isValid('１２３４５６７８９００１００'), isFalse);
    expect(caepf.isValid(''), isFalse);
  });

  test('returns false, not an error, for a value over 256 code points', () {
    expect(caepf.isValid('0' * 257), isFalse);
    expect(
      () => caepf.format('0' * 257),
      throwsA(isA<caepf.BrasilInterfaceException>()),
    );
  });

  test('formats 14 digits as ddd.ddd.ddd/ddd-dd (R7)', () {
    expect(caepf.format('12345678900100'), '123.456.789/001-00');
    expect(caepf.format(' 123 456 789 001 00 '), '123.456.789/001-00');
    expect(caepf.format('12345678900101'), '123.456.789/001-01');
  });

  test(
    'format names the rule that fails: R1 length, R2 any other character',
    () {
      expect(
        () => caepf.format('123456789001'),
        _error(caepf.ErrorKind.invalidInput, 'caepf.R1'),
      );
      expect(
        () => caepf.format(''),
        _error(caepf.ErrorKind.invalidInput, 'caepf.R1'),
      );
      expect(
        () => caepf.format('1234567890010A'),
        _error(caepf.ErrorKind.invalidInput, 'caepf.R2'),
      );
      expect(
        () => caepf.format('1234567890010/'),
        _error(caepf.ErrorKind.invalidInput, 'caepf.R1'),
      );
      expect(
        () => caepf.format('１２３４５６７８９００１００'),
        _error(caepf.ErrorKind.invalidInput, 'caepf.R2'),
      );
    },
  );

  test(
    'parse returns the 14 digits without checking the check digits (R8)',
    () {
      expect(caepf.parse('123.456.789/001-00'), '12345678900100');
      expect(caepf.parse('12345678900101'), '12345678900101');
      expect(
        () => caepf.parse('1234567890010'),
        _error(caepf.ErrorKind.invalidInput, 'caepf.R1'),
      );
      expect(
        () => caepf.parse('123_456_789_001_00'),
        _error(caepf.ErrorKind.invalidInput, 'caepf.R2'),
      );
    },
  );
}
