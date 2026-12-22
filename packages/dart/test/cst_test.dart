import 'package:brasil_interface/cst.dart' as cst;
import 'package:test/test.dart';

void main() {
  test('accepts an origin from 0 to 8 with a Table B code in force', () {
    for (final v in [
      '000',
      '102',
      '590',
      '500',
      '051',
      '090',
      '040',
      '041',
      '015',
      '053',
      '061',
      '070',
    ]) {
      expect(cst.isValid(v), isTrue, reason: v);
    }
    expect(cst.isValid(' 590 '), isTrue);
  });

  test('rejects the revoked codes 12, 13, 52, 72 and 74, a code outside Table '
      'B, an origin of 9, and a wrong shape', () {
    for (final v in [
      '012',
      '013',
      '052',
      '072',
      '074',
      '101',
      '900',
      '930',
      '00',
      '0000',
      'A00',
      '0A0',
      '0 00',
      '',
    ]) {
      expect(cst.isValid(v), isFalse, reason: v);
    }
  });
}
