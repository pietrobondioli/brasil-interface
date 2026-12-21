import 'package:brasil_interface/src/respond.dart';
import 'package:test/test.dart';

void main() {
  test('defaults missing args and options', () {
    expect(respond('{"fn": "cpf.isValid", "args": ["52998224725"]}'), {
      'returns': true,
    });
    expect(respond('{"fn": "cpf.generate"}'), {'returns': isA<String>()});
  });

  test('generates every function that has no conformance case', () {
    for (final fn in [
      'cnh.generate',
      'cnpj.generate',
      'pis.generate',
      'renavam.generate',
      'voterId.generate',
    ]) {
      expect(respond('{"fn": "$fn"}'), {'returns': isA<String>()});
    }
  });

  test('reports an unknown function and any other failure as a crash', () {
    expect(respond('{"fn": "nope.fn"}'), {
      'crash': 'unknown function: nope.fn',
    });
    expect(respond('not json'), {'crash': contains('FormatException')});
    expect(respond('{"fn": "cpf.isValid", "args": [1]}'), {
      'crash': isA<String>(),
    });
  });
}
