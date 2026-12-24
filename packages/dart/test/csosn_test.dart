import 'package:brasil_interface/csosn.dart' as csosn;
import 'package:test/test.dart';

void main() {
  test('accepts the 10 codes of Annex III-A, with spaces at the ends', () {
    for (final v in [
      '101',
      '102',
      '103',
      '201',
      '202',
      '203',
      '300',
      '400',
      '500',
      '900',
    ]) {
      expect(csosn.isValid(v), isTrue, reason: v);
    }
    expect(csosn.isValid(' 101 '), isTrue);
  });

  test('rejects another code, a wrong length, a letter, a space inside and an '
      'empty string', () {
    for (final v in ['104', '000', '012', '1001', '10', 'A01', '1.01', '']) {
      expect(csosn.isValid(v), isFalse, reason: v);
    }
  });

  test('returns false, not an error, for a value over 256 code points', () {
    expect(csosn.isValid('1' * 257), isFalse);
  });
}
