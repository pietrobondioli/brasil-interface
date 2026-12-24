import 'package:brasil_interface/pix_key.dart' as pix_key;
import 'package:test/test.dart';

/// A BrasilInterfaceException that names [rule].
Matcher _rule(String rule) =>
    isA<pix_key.BrasilInterfaceException>().having((e) => e.rule, 'rule', rule);

void main() {
  test('accepts one key of each type and names it', () {
    expect(pix_key.isValid('+5511987654321'), isTrue);
    expect(pix_key.getInfo('+5511987654321').type, 'phone');
    expect(pix_key.getInfo('pix@bcb.gov.br').type, 'email');
    expect(pix_key.getInfo('72424561770').type, 'cpf');
    expect(pix_key.getInfo('18256702000104').type, 'cnpj');
    expect(
      pix_key.getInfo('123e4567-e89b-42d3-a456-426614174000').type,
      'random',
    );
  });

  test('prints the type of a key', () {
    expect(
      pix_key.getInfo('pix@bcb.gov.br').toString(),
      'PixKeyInfo(type: email)',
    );
  });

  test('rejects a phone whose DDD is not in the table', () {
    expect(pix_key.isValid('+5510987654321'), isFalse);
    expect(
      () => pix_key.getInfo('+5510987654321'),
      throwsA(
        isA<pix_key.BrasilInterfaceException>()
            .having((e) => e.kind, 'kind', pix_key.ErrorKind.invalidInput)
            .having((e) => e.rule, 'rule', 'pixKey.R2')
            .having((e) => e.function, 'function', 'pixKey.getInfo'),
      ),
    );
  });

  test('rejects an e-mail with no part on one side of the @', () {
    expect(() => pix_key.getInfo('a@@b.com'), throwsA(_rule('pixKey.R9')));
    expect(() => pix_key.getInfo('@b.com'), throwsA(_rule('pixKey.R9')));
  });

  test('rejects an e-mail with a space or over 77 characters', () {
    expect(() => pix_key.getInfo('a b@c.com'), throwsA(_rule('pixKey.R3')));
    expect(pix_key.isValid('${'a' * 71}@b.com'), isTrue);
    expect(
      () => pix_key.getInfo('${'a' * 72}@b.com'),
      throwsA(_rule('pixKey.R3')),
    );
  });

  test('rejects a 36-character value that is not a random key', () {
    expect(
      () => pix_key.getInfo('123e4567-e89b-42d3-a456-42661417400X'),
      throwsA(_rule('pixKey.R6')),
    );
  });

  test('counts characters, not UTF-16 units, to choose the type', () {
    // Eleven characters, two of them outside the BMP: a CPF length, so R4.
    expect(pix_key.isValid('😀' * 11), isFalse);
    expect(() => pix_key.getInfo('😀' * 11), throwsA(_rule('pixKey.R4')));
  });

  test('rejects a value of another length or over 256 characters', () {
    expect(() => pix_key.getInfo('12345'), throwsA(_rule('pixKey.R1')));
    expect(pix_key.isValid('a' * 300), isFalse);
    expect(() => pix_key.getInfo('a' * 300), throwsA(_rule('pixKey.R1')));
  });
}
