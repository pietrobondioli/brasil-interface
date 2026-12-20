import 'package:brasil_interface/voter_id.dart' as voter_id;
import 'package:test/test.dart';

void main() {
  test(
    'permissive accepts a remainder-0 check digit for SP or MG, strict does not',
    () {
      expect(voter_id.isValid('100000010108'), isTrue);
      expect(
        voter_id.isValid('100000010108', mode: voter_id.Mode.permissive),
        isTrue,
      );
      expect(
        voter_id.isValid('100000010108', mode: voter_id.Mode.strict),
        isFalse,
      );
    },
  );

  test('getInfo returns the UF, Exterior for code 28', () {
    expect(voter_id.getInfo('102345670388').uf, 'RJ');
    expect(voter_id.getInfo('102345672887').uf, 'Exterior');
  });

  test('getInfo separates a bad UF code from a bad check digit', () {
    expect(
      () => voter_id.getInfo('102345672984'),
      throwsA(
        isA<voter_id.BrasilInterfaceException>().having(
          (e) => e.kind,
          'kind',
          voter_id.ErrorKind.invalidInput,
        ),
      ),
    );
    expect(
      () => voter_id.getInfo('102345670389'),
      throwsA(
        isA<voter_id.BrasilInterfaceException>().having(
          (e) => e.kind,
          'kind',
          voter_id.ErrorKind.invalidCheckDigit,
        ),
      ),
    );
  });

  test('generates values that pass isValid in strict mode', () {
    final value = voter_id.generate();
    expect(voter_id.isValid(value, mode: voter_id.Mode.strict), isTrue);
  });
}
