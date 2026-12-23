import 'package:brasil_interface/credit_card.dart' as credit_card;
import 'package:test/test.dart';

void main() {
  test('isValid accepts a Luhn-valid number of 12 to 19 digits', () {
    expect(credit_card.isValid('424242424242'), isTrue);
    expect(credit_card.isValid('378282246310005'), isTrue);
    expect(credit_card.isValid('4242424242424242'), isTrue);
    expect(credit_card.isValid('4242424242424242428'), isTrue);
  });

  test('isValid trims the ends and drops ASCII spaces, nothing else', () {
    expect(credit_card.isValid('  4242 4242 4242 4242 '), isTrue);
    expect(credit_card.isValid('4242-4242-4242-4242'), isFalse);
    expect(credit_card.isValid('4242a42424242424'), isFalse);
  });

  test('isValid rejects a bad length, a bad check digit and empty input', () {
    for (final value in [
      '',
      '42424242424',
      '42424242424242424242',
      '4242424242424243',
    ]) {
      expect(credit_card.isValid(value), isFalse, reason: value);
    }
  });

  test('isValid accepts all zeros of a valid length (R5)', () {
    expect(credit_card.isValid('0000000000000000'), isTrue);
  });
}
