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

  test('rejects a key the function does not declare, at the boundary', () {
    const req =
        '{"fn": "cpf.parse", "args": ["52998224725"], '
        '"options": {"mode": "strict"}}';
    expect(respond(req), {
      'error': {
        'kind': 'invalid_argument',
        'function': 'cpf.parse',
        'message': 'cpf.parse: unknown option mode',
        'rule': null,
        'field': 'mode',
      },
    });
    const build = '{"fn": "pixCode.build", "args": [{"ammount": "1"}]}';
    expect(respond(build), {
      'error': {
        'kind': 'invalid_argument',
        'function': 'pixCode.build',
        'message': 'pixCode.build: unknown field ammount',
        'rule': null,
        'field': 'ammount',
      },
    });
  });

  test('options that are not a JSON object are invalid_argument', () {
    for (final options in ['"x"', '1', '[1]', 'null']) {
      expect(
        respond(
          '{"fn": "cpf.format", "args": ["52998224725"], "options": $options}',
        ),
        {
          'error': {
            'kind': 'invalid_argument',
            'function': 'cpf.format',
            'message': 'cpf.format: options must be a JSON object',
            'rule': null,
            'field': 'options',
          },
        },
      );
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
