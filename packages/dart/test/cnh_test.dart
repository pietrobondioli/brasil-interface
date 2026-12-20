import 'package:brasil_interface/cnh.dart' as cnh;
import 'package:test/test.dart';

void main() {
  test('accepts a CNH whose check digits use the dsc rule', () {
    expect(cnh.isValid('62472927637'), isTrue);
    expect(cnh.isValid('62472927630'), isFalse);
  });

  test('rejects a number whose 11 digits are all the same', () {
    expect(cnh.isValid('00000000000'), isFalse);
    expect(cnh.isValid('11111111111'), isFalse);
  });

  test('generates values that pass isValid', () {
    expect(cnh.isValid(cnh.generate()), isTrue);
  });
}
