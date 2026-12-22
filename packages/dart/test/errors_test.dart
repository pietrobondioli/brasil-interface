import 'package:brasil_interface/cpf.dart' as cpf;
import 'package:test/test.dart';

void main() {
  test('toString names the kind and the function', () {
    const error = cpf.BrasilInterfaceException(
      cpf.ErrorKind.outOfRange,
      'cpf.parse',
      'too far',
      rule: 'cpf.R1',
    );
    expect(
      error.toString(),
      'BrasilInterfaceException(outOfRange, cpf.parse): too far',
    );
  });
}
