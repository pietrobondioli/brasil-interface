import 'package:brasil_interface/cei.dart' as cei;
import 'package:test/test.dart';

Matcher _error(cei.ErrorKind kind, String rule) => throwsA(
  isA<cei.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('cei.')),
);

void main() {
  test('accepts 12 digits with the mask, separators or none (R1, R2)', () {
    expect(cei.isValid('212345678916'), isTrue);
    expect(cei.isValid('21.234.56789/16'), isTrue);
    expect(cei.isValid(' 21 234 567 891 6 '), isTrue);
  });

  test('checks the check digit (R3)', () {
    expect(cei.isValid('212345678917'), isFalse);
    expect(cei.isValid('212345678910'), isFalse);
  });

  test('rejects a wrong length, a letter, a symbol and full-width digits', () {
    expect(cei.isValid('21234567891'), isFalse);
    expect(cei.isValid('2123456789160'), isFalse);
    expect(cei.isValid('2123456789A6'), isFalse);
    expect(cei.isValid('21,234,567,891,6'), isFalse);
    expect(cei.isValid('２１２３４５６７８９１６'), isFalse);
    expect(cei.isValid(''), isFalse);
  });

  test('returns false, not an error, for a value over 256 code points', () {
    expect(cei.isValid('0' * 257), isFalse);
    expect(
      () => cei.format('0' * 257),
      throwsA(isA<cei.BrasilInterfaceException>()),
    );
  });

  test('formats 12 digits as dd.ddd.ddddd/dd (R4)', () {
    expect(cei.format('212345678916'), '21.234.56789/16');
    expect(cei.format(' 21 234 567 891 6 '), '21.234.56789/16');
    expect(cei.format('212345678917'), '21.234.56789/17');
  });

  test(
    'format names the rule that fails: R1 length, R2 any other character',
    () {
      expect(
        () => cei.format('21234567891'),
        _error(cei.ErrorKind.invalidInput, 'cei.R1'),
      );
      expect(
        () => cei.format('2123456789A6'),
        _error(cei.ErrorKind.invalidInput, 'cei.R2'),
      );
      expect(
        () => cei.format('２１２３４５６７８９１６'),
        _error(cei.ErrorKind.invalidInput, 'cei.R2'),
      );
    },
  );

  test('parse returns the 12 digits without checking the check digit (R5)', () {
    expect(cei.parse('21.234.56789/16'), '212345678916');
    expect(cei.parse('212345678917'), '212345678917');
    expect(
      () => cei.parse('2123456789160'),
      _error(cei.ErrorKind.invalidInput, 'cei.R1'),
    );
    expect(
      () => cei.parse('2123456789A6'),
      _error(cei.ErrorKind.invalidInput, 'cei.R2'),
    );
  });
}
