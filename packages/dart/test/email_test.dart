import 'package:brasil_interface/email.dart' as email;
import 'package:test/test.dart';

void main() {
  test('accepts the usual forms, including one-label domains', () {
    expect(email.isValid('pietro@example.com'), isTrue);
    expect(email.isValid('a@b'), isTrue);
    expect(email.isValid('user@192.168.0.1'), isTrue);
    expect(email.isValid('a..b@example.com'), isTrue);
    expect(email.isValid('USER@EXAMPLE.COM'), isTrue);
  });

  test('rejects a missing or repeated @, spaces and quoted local parts', () {
    expect(email.isValid('userexample.com'), isFalse);
    expect(email.isValid('user@@example.com'), isFalse);
    expect(email.isValid('a@b@c'), isFalse);
    expect(email.isValid('user name@example.com'), isFalse);
    expect(email.isValid('"a b"@example.com'), isFalse);
    expect(email.isValid('user@[192.168.0.1]'), isFalse);
  });

  test('checks each domain label: 1 to 63 characters, no edge hyphen (R4)', () {
    final label63 = 'a' * 63;
    final label64 = 'a' * 64;
    expect(email.isValid('user@$label63.com'), isTrue);
    expect(email.isValid('user@$label64.com'), isFalse);
    expect(email.isValid('user@-example.com'), isFalse);
    expect(email.isValid('user@example-.com'), isFalse);
    expect(email.isValid('user@example.com.'), isFalse);
  });

  test('rejects non-ASCII letters (R8)', () {
    expect(email.isValid('usuário@exemplo.com.br'), isFalse);
  });

  test('trims the value and counts the cap before the trim (R1, R2)', () {
    expect(email.isValid('user@example.com '), isTrue);
    expect(email.isValid(' user@example.com'), isTrue);
    // 244 + 12 = 256 code points: the longest value the cap lets through.
    expect(email.isValid('${'a' * 244}@example.com'), isTrue);
    // A leading space takes the raw value to 257 code points: false.
    expect(email.isValid(' ${'a' * 244}@example.com'), isFalse);
    expect(email.isValid('${'a' * 245}@example.com'), isFalse);
  });

  test('is false for an empty or blank value (R11)', () {
    expect(email.isValid(''), isFalse);
    expect(email.isValid('   '), isFalse);
  });
}
