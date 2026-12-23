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
        'message': isNotEmpty,
        'rule': isNotEmpty,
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
          'message': isNotEmpty,
          'rule': isNotEmpty,
          'field': 'mode',
        },
      },
    );
    expect(await respond('{"fn": "ibge.listStates", "options": "x"}'), {
      'error': {
        'kind': 'invalid_argument',
        'function': 'ibge.listStates',
        'message': isNotEmpty,
        'rule': isNotEmpty,
        'field': 'options',
      },
    });
  });

  test('an option of the wrong type is refused before any request', () async {
    for (final (key, value) in [
      ('timeout', '"1"'),
      ('baseUrl', '1'),
      ('userAgent', '[]'),
    ]) {
      expect(
        await respond('{"fn": "ibge.listStates", "options": {"$key": $value}}'),
        {
          'error': {
            'kind': 'invalid_argument',
            'function': 'ibge.listStates',
            'message': isNotEmpty,
            'rule': isNotEmpty,
            'field': key,
          },
        },
      );
    }
  });

  test('a bad date names its argument', () async {
    for (final (args, field) in [
      ('[433, "x", "2024-01-01"]', 'startDate'),
      ('[433, "2024-01-01", "x"]', 'endDate'),
    ]) {
      expect(await respond('{"fn": "bcbSgs.getSeries", "args": $args}'), {
        'error': {
          'kind': 'invalid_input',
          'function': 'bcbSgs.getSeries',
          'message': isNotEmpty,
          'rule': isNotEmpty,
          'field': field,
        },
      });
    }
  });

  test('an argument that is not text names its own rule', () async {
    for (final args in ['[null, "2024-01-02"]', '[]']) {
      expect(await respond('{"fn": "bcbPtax.getRate", "args": $args}'), {
        'error': {
          'kind': 'invalid_input',
          'function': 'bcbPtax.getRate',
          'message': isNotEmpty,
          'rule': 'bcbPtax.R1',
          'field': isNull,
        },
      });
    }
  });

  test('a request that is not JSON is a crash', () async {
    expect(await respond('not json'), {'crash': startsWith('FormatException')});
  });

  test('a provider outside its choices is invalid_argument', () async {
    expect(
      await respond(
        '{"fn": "cep.getAddressInfo", "args": ["01001000"], '
        '"options": {"provider": "cepAberto"}}',
      ),
      {
        'error': {
          'kind': 'invalid_argument',
          'function': 'cep.getAddressInfo',
          'message': isNotEmpty,
          'rule': 'C-OPT-2',
          'field': 'provider',
        },
      },
    );
  });

  test('an error names its kind in protocol form', () {
    const e = BrasilInterfaceApiException(
      ErrorKind.invalidArgument,
      'ibge.getCnae',
      'bad',
      rule: 'C-OPT-1',
    );
    expect(e.toString(), contains('invalidArgument'));
  });
}
