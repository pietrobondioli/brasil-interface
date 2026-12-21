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

  test('an error carries the five C-ERR-3 fields', () {
    expect(respond('{"fn": "date.getHolidays", "args": [0]}'), {
      'error': {
        'kind': 'invalid_argument',
        'function': 'date.getHolidays',
        'message': 'date.getHolidays: year must be 1 to 9999',
        'rule': null,
        'field': 'year',
      },
    });
    expect(respond('{"fn": "cpf.format", "args": ["123"]}'), {
      'error': {
        'kind': 'invalid_input',
        'function': 'cpf.format',
        'message': isNotEmpty,
        'rule': null,
        'field': null,
      },
    });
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
