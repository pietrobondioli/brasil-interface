// A text argument of the eval registry that is missing or not a string is
// invalid_input before the call (C-NORM-1).
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/registry.dart';
import 'package:test/test.dart';

void main() {
  test('a text argument that is not a string is invalid_input (C-NORM-1)', () {
    for (final args in <List<Object?>>[
      [],
      [1],
      [null],
    ]) {
      expect(
        () => registry['cpf.isValid']!(args, const Options('cpf.isValid', {})),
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
}
