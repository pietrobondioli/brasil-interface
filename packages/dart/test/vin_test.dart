import 'package:brasil_interface/vin.dart' as vin;
import 'package:test/test.dart';

void main() {
  test('permissive checks the shape and year code, not the 9th digit', () {
    expect(vin.isValid('5GZCZ43D13S812715'), isTrue);
    expect(vin.isValid('SGZCZ43D13S812715'), isTrue);
    expect(vin.isValid('1M8GDM9A0KP042788'), isTrue);
  });

  test('isValid trims, folds case and drops ASCII spaces', () {
    expect(vin.isValid('1m8gdm9axkp042788'), isTrue);
    expect(vin.isValid(' 1M8GDM9A XKP042788 '), isTrue);
  });

  test('isValid rejects a wrong length and the letters I, O and Q', () {
    expect(vin.isValid('1M8GDM9AXKP04278'), isFalse);
    expect(vin.isValid('1M8GDM9AIKP042788'), isFalse);
    expect(vin.isValid('1M8GDM9AOKP042788'), isFalse);
    expect(vin.isValid('1M8GDM9AQKP042788'), isFalse);
  });

  test('isValid rejects U, Z and 0 in the year code position', () {
    expect(vin.isValid('1M8GDM9AXUP042788'), isFalse);
    expect(vin.isValid('1M8GDM9AXZP042788'), isFalse);
    expect(vin.isValid('1M8GDM9AX0P042788'), isFalse);
  });

  test('accepts each of the 30 model year codes in the 10th position', () {
    const codes = 'ABCDEFGHJKLMNPRSTVWXY123456789';
    expect(codes.length, 30);
    for (final code in codes.split('')) {
      expect(vin.isValid('1M8GDM9AX${code}P042788'), isTrue, reason: code);
    }
  });

  test('strict accepts a 9th digit that matches the check digit', () {
    expect(vin.isValid('5GZCZ43D13S812715', mode: vin.Mode.strict), isTrue);
    expect(vin.isValid('1M8GDM9AXKP042788', mode: vin.Mode.strict), isTrue);
  });

  test('strict rejects a 9th digit that does not match the check digit', () {
    expect(vin.isValid('1M8GDM9A0KP042788', mode: vin.Mode.strict), isFalse);
    expect(vin.isValid('SGZCZ43D13S812715', mode: vin.Mode.strict), isFalse);
    expect(vin.isValid('WP0ZZZ99ZTS392124', mode: vin.Mode.strict), isFalse);
  });

  test('strict still rejects a bad year code', () {
    expect(vin.isValid('1M8GDM9AXUP042788', mode: vin.Mode.strict), isFalse);
  });
}
