import 'package:brasil_interface/gtin.dart' as gtin;
import 'package:test/test.dart';

Matcher _error(gtin.ErrorKind kind, String rule) => throwsA(
  isA<gtin.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('gtin.')),
);

void main() {
  test('accepts GTIN-8, 12, 13 and 14 with the check digit right', () {
    expect(gtin.isValid('73513537'), isTrue);
    expect(gtin.isValid('036000291452'), isTrue);
    expect(gtin.isValid('6291041500213'), isTrue);
    expect(gtin.isValid('10614141000415'), isTrue);
    expect(gtin.isValid('4006381333931'), isTrue);
    expect(gtin.isValid('04006381333931'), isTrue);
  });

  test('rejects a wrong check digit', () {
    expect(gtin.isValid('6291041500214'), isFalse);
    expect(gtin.isValid('73513538'), isFalse);
    expect(gtin.isValid('6291041500210'), isFalse);
  });

  test('gives check digit 0 when the weighted sum is a multiple of 10', () {
    expect(gtin.isValid('50000050'), isTrue);
    expect(gtin.isValid('00000000'), isTrue);
    expect(gtin.isValid('50000058'), isFalse);
    expect(gtin.getInfo('50000050').checkDigit, '0');
  });

  test('accepts only lengths 8, 12, 13 and 14', () {
    expect(gtin.isValid('1234567'), isFalse);
    expect(gtin.isValid('123456789'), isFalse);
    expect(gtin.isValid('1234567890'), isFalse);
    expect(gtin.isValid('36000291452'), isFalse);
    expect(gtin.isValid('123456789012345'), isFalse);
  });

  test('removes spaces, and rejects hyphens, dots and full-width digits', () {
    expect(gtin.isValid('4 006 381 333 931'), isTrue);
    expect(gtin.isValid('  4006381333931\t'), isTrue);
    expect(gtin.isValid('4006-381-333931'), isFalse);
    expect(gtin.isValid('4006.381.333931'), isFalse);
    expect(gtin.isValid('４００６３８１３３３９３１'), isFalse);
  });

  test('rejects an empty string and a value over the 256 code point cap', () {
    expect(gtin.isValid(''), isFalse);
    expect(gtin.isValid('   '), isFalse);
    expect(gtin.isValid('0' * 257), isFalse);
  });

  test('gets the GTIN type, canonical value and check digit', () {
    final g8 = gtin.getInfo('73513537');
    expect(g8.type, 'GTIN-8');
    expect(g8.value, '73513537');
    expect(g8.checkDigit, '7');

    final g12 = gtin.getInfo('036000291452');
    expect(g12.type, 'GTIN-12');
    expect(g12.value, '036000291452');
    expect(g12.checkDigit, '2');

    final g13 = gtin.getInfo('6291041500213');
    expect(g13.type, 'GTIN-13');
    expect(g13.value, '6291041500213');
    expect(g13.checkDigit, '3');

    final g14 = gtin.getInfo('04006381333931');
    expect(g14.type, 'GTIN-14');
    expect(g14.value, '04006381333931');
    expect(g14.checkDigit, '1');

    final spaced = gtin.getInfo('4 006 381 333 931');
    expect(spaced.type, 'GTIN-13');
    expect(spaced.value, '4006381333931');
  });

  test('a wrong length is invalid_input (R1), a wrong digit is R3', () {
    expect(
      () => gtin.getInfo('1234567'),
      _error(gtin.ErrorKind.invalidInput, 'gtin.R1'),
    );
    expect(
      () => gtin.getInfo(''),
      _error(gtin.ErrorKind.invalidInput, 'gtin.R1'),
    );
    expect(
      () => gtin.getInfo('6291041500214'),
      _error(gtin.ErrorKind.invalidCheckDigit, 'gtin.R3'),
    );
  });
}
