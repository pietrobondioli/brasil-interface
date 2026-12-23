// A text argument of the eval registry that is missing or not text is
// invalid_input (C-NORM-1), after the option checks (C-SIG-12). A predicate
// answers false for it (C-SIG-1).
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/registry.dart';
import 'package:test/test.dart';

void main() {
  test('a missing text argument is invalid_input (C-NORM-1)', () {
    for (final fn in ['cpf.format', 'cpf.parse', 'text.capitalize']) {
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

  test('an option is checked before a value that is not text (C-SIG-12)', () {
    expect(
      () => registry['date.isHoliday']!([
        null,
      ], const Options('date.isHoliday', {'uf': 'XX'})),
      throwsA(
        isA<BrasilInterfaceException>().having(
          (e) => e.rule,
          'rule',
          'C-NORM-9',
        ),
      ),
    );
  });

  test('a predicate is false for a non-string value (C-SIG-1)', () {
    for (final v in <Object?>[1, null]) {
      expect(
        registry['cpf.isValid']!([v], const Options('cpf.isValid', {})),
        isFalse,
      );
    }
  });

  test('format and parse refuse a non-string (C-NORM-1)', () {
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
