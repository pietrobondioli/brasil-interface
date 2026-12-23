// A text argument of the eval registry that is missing is invalid_input before
// the call (C-NORM-1). A predicate answers false for one that is not a string
// (C-SIG-1); a format or parse raises invalid_input.
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/registry.dart';
import 'package:test/test.dart';

void main() {
  test('a missing text argument is invalid_input (C-NORM-1)', () {
    for (final fn in ['cpf.isValid', 'cpf.format', 'cpf.parse']) {
      expect(
        () => registry[fn]!([], const Options('x', {})),
        throwsA(
          isA<BrasilInterfaceException>().having(
            (e) => e.kind,
            'kind',
            ErrorKind.invalidInput,
          ),
        ),
      );
    }
  });

  test('a predicate answers false for a text argument that is not a string (C-SIG-1)', () {
    for (final v in <Object?>[1, null]) {
      expect(registry['cpf.isValid']!([v], const Options('cpf.isValid', {})), isFalse);
    }
  });

  test('format and parse raise invalid_input for a text argument that is not a string (C-NORM-1)', () {
    for (final fn in ['cpf.format', 'cpf.parse']) {
      for (final v in <Object?>[1, null]) {
        expect(
          () => registry[fn]!([v], const Options('x', {})),
          throwsA(
            isA<BrasilInterfaceException>().having(
              (e) => e.kind,
              'kind',
              ErrorKind.invalidInput,
            ),
          ),
        );
      }
    }
  });
}
