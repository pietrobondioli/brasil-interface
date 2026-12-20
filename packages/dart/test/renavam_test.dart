import 'package:brasil_interface/renavam.dart' as renavam;
import 'package:test/test.dart';

void main() {
  test('accepts 11 digits and pads a 9-digit historical code with 00', () {
    expect(renavam.isValid('63977791104'), isTrue);
    expect(renavam.isValid('123456789'), isTrue);
    expect(renavam.isValid('639777911'), isFalse);
  });

  test('generates values that pass isValid', () {
    expect(renavam.isValid(renavam.generate()), isTrue);
    expect(renavam.generate(), hasLength(11));
  });
}
