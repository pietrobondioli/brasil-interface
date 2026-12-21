import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/respond.dart';
import 'package:test/test.dart';

void main() {
  test('an unknown function is a crash', () async {
    expect(await respond('{"fn": "ibge.nope"}'), {
      'crash': 'unknown function: ibge.nope',
    });
  });

  test('an error carries the five C-ERR-3 fields', () async {
    expect(await respond('{"fn": "ibge.getCnae", "args": ["123"]}'), {
      'error': {
        'kind': 'invalid_argument',
        'function': 'ibge.getCnae',
        'message': 'ibge.getCnae: code is not 7 digits',
        'rule': null,
        'field': 'code',
      },
    });
  });

  test('rejects an undeclared option before any request', () async {
    expect(
      await respond('{"fn": "ibge.listStates", "options": {"mode": "strict"}}'),
      {
        'error': {
          'kind': 'invalid_argument',
          'function': 'ibge.listStates',
          'message': 'ibge.listStates: unknown option mode',
          'rule': null,
          'field': 'mode',
        },
      },
    );
    expect(await respond('{"fn": "ibge.listStates", "options": "x"}'), {
      'error': {
        'kind': 'invalid_argument',
        'function': 'ibge.listStates',
        'message': 'ibge.listStates: options must be a JSON object',
        'rule': null,
        'field': 'options',
      },
    });
  });

  test('a request that is not JSON is a crash', () async {
    expect(await respond('not json'), {'crash': startsWith('FormatException')});
  });

  test('an error names its kind in protocol form', () {
    const e = BrasilInterfaceApiException(
      ErrorKind.invalidArgument,
      'ibge.getCnae',
      'bad',
    );
    expect(e.toString(), contains('invalidArgument'));
  });
}
