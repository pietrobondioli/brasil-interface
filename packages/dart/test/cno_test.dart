import 'package:brasil_interface/cno.dart' as cno;
import 'package:test/test.dart';

Matcher _error(cno.ErrorKind kind, String rule) => throwsA(
  isA<cno.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('cno.')),
);

void main() {
  test('accepts 12 digits with the mask, separators or none (R1, R2)', () {
    expect(cno.isValid('212345678916'), isTrue);
    expect(cno.isValid('21.234.56789/16'), isTrue);
    expect(cno.isValid(' 21 234 567 891 6 '), isTrue);
  });

  test('checks the check digit (R3)', () {
    expect(cno.isValid('212345678917'), isFalse);
    expect(cno.isValid('212345678910'), isFalse);
  });

  test('rejects a wrong length, a letter, a symbol and full-width digits', () {
    expect(cno.isValid('21234567891'), isFalse);
    expect(cno.isValid('2123456789160'), isFalse);
    expect(cno.isValid('2123456789A6'), isFalse);
    expect(cno.isValid('21,234,567,891,6'), isFalse);
    expect(cno.isValid('２１２３４５６７８９１６'), isFalse);
    expect(cno.isValid(''), isFalse);
  });

  test('returns false, not an error, for a value over 256 code points', () {
    expect(cno.isValid('0' * 257), isFalse);
    expect(
      () => cno.format('0' * 257),
      throwsA(isA<cno.BrasilInterfaceException>()),
    );
  });

  test('formats 12 digits as dd.ddd.ddddd/dd (R4)', () {
    expect(cno.format('212345678916'), '21.234.56789/16');
    expect(cno.format(' 21 234 567 891 6 '), '21.234.56789/16');
    expect(cno.format('212345678917'), '21.234.56789/17');
  });

  test(
    'format names the rule that fails: R1 length, R2 any other character',
    () {
      expect(
        () => cno.format('21234567891'),
        _error(cno.ErrorKind.invalidInput, 'cno.R1'),
      );
      expect(
        () => cno.format('2123456789A6'),
        _error(cno.ErrorKind.invalidInput, 'cno.R2'),
      );
      expect(
        () => cno.format('２１２３４５６７８９１６'),
        _error(cno.ErrorKind.invalidInput, 'cno.R2'),
      );
    },
  );

  test('parse returns the 12 digits without checking the check digit (R5)', () {
    expect(cno.parse('21.234.56789/16'), '212345678916');
    expect(cno.parse('212345678917'), '212345678917');
    expect(
      () => cno.parse('2123456789160'),
      _error(cno.ErrorKind.invalidInput, 'cno.R1'),
    );
    expect(
      () => cno.parse('2123456789A6'),
      _error(cno.ErrorKind.invalidInput, 'cno.R2'),
    );
  });
}
