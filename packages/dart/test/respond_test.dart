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
        'message': isNotEmpty,
        'rule': isNotEmpty,
        'field': 'year',
      },
    });
    expect(respond('{"fn": "cpf.format", "args": ["123"]}'), {
      'error': {
        'kind': 'invalid_input',
        'function': 'cpf.format',
        'message': isNotEmpty,
        'rule': isNotEmpty,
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
        'message': isNotEmpty,
        'rule': isNotEmpty,
        'field': 'mode',
      },
    });
    const build = '{"fn": "pixCode.build", "args": [{"ammount": "1"}]}';
    expect(respond(build), {
      'error': {
        'kind': 'invalid_argument',
        'function': 'pixCode.build',
        'message': isNotEmpty,
        'rule': isNotEmpty,
        'field': 'ammount',
      },
    });
  });

  test('a field that is not text is pixCode.R34 naming it', () {
    const req =
        '{"fn": "pixCode.build", "args": [{"pixKey": "k", "merchantName": "n", '
        '"merchantCity": "c", "amount": 1}]}';
    expect(respond(req), {
      'error': {
        'kind': 'invalid_argument',
        'function': 'pixCode.build',
        'message': isNotEmpty,
        'rule': 'pixCode.R34',
        'field': 'amount',
      },
    });
  });

  test('options that are not a JSON object are invalid_argument', () {
    for (final options in ['"x"', '1', '[1]']) {
      expect(
        respond(
          '{"fn": "cpf.format", "args": ["52998224725"], "options": $options}',
        ),
        {
          'error': {
            'kind': 'invalid_argument',
            'function': 'cpf.format',
            'message': isNotEmpty,
            'rule': isNotEmpty,
            'field': 'options',
          },
        },
      );
    }
  });

  test('an option of the wrong type is invalid_argument naming it', () {
    for (final (fn, arg, key, value) in [
      ('cpf.format', '"52998224725"', 'obfuscate', '1'),
      ('voterId.isValid', '"102345670388"', 'mode', '1'),
      ('date.getHolidays', '2026', 'uf', '1'),
    ]) {
      expect(
        respond('{"fn": "$fn", "args": [$arg], "options": {"$key": $value}}'),
        {
          'error': {
            'kind': 'invalid_argument',
            'function': fn,
            'message': isNotEmpty,
            'rule': isNotEmpty,
            'field': key,
          },
        },
      );
    }
  });

  test('an enum option outside its choices is invalid_argument naming it', () {
    expect(
      respond(
        '{"fn": "licensePlate.generate", "options": {"plateFormat": "nope"}}',
      ),
      {
        'error': {
          'kind': 'invalid_argument',
          'function': 'licensePlate.generate',
          'message': isNotEmpty,
          'rule': 'C-OPT-2',
          'field': 'plateFormat',
        },
      },
    );
  });

  test('a null option, or null options, means absent', () {
    expect(
      respond(
        '{"fn": "date.isHoliday", "args": ["2026-01-01"], '
        '"options": {"uf": null}}',
      ),
      {'returns': true},
    );
    for (final options in ['null', '{"obfuscate": null}']) {
      expect(
        respond(
          '{"fn": "cpf.format", "args": ["52998224725"], "options": $options}',
        ),
        {'returns': '529.982.247-25'},
      );
    }
  });

  test('an enum string is read exactly', () {
    expect(
      respond(
        '{"fn": "voterId.isValid", "args": ["102345670388"], '
        '"options": {"mode": "STRICT"}}',
      ),
      {
        'error': {
          'kind': 'invalid_argument',
          'function': 'voterId.isValid',
          'message': isNotEmpty,
          'rule': 'C-OPT-2',
          'field': 'mode',
        },
      },
    );
  });

  test('reports an unknown function and a bad JSON line as a crash', () {
    expect(respond('{"fn": "nope.fn"}'), {
      'crash': 'unknown function: nope.fn',
    });
    expect(respond('not json'), {'crash': contains('FormatException')});
  });

  test('a request Dart cannot send is refused', () {
    for (final (fn, args, message) in [
      (
        'cpf.isValid',
        '[1]',
        'not representable: argument 0 is a String in Dart',
      ),
      (
        'date.differenceInBusinessDays',
        '[1, null]',
        'not representable: argument 1 is a String in Dart',
      ),
      (
        'cpf.isValid',
        '["52998224725", "x"]',
        'cpf.isValid takes 1 arguments, got 2',
      ),
    ]) {
      expect(respond('{"fn": "$fn", "args": $args}'), {'refused': message});
    }
  });

  test('another error comes before an argument that is not text', () {
    for (final (request, rule) in [
      (
        '{"fn": "date.isBusinessDay", "args": [5], "options": {"uf": "XX"}}',
        'C-NORM-9',
      ),
      ('{"fn": "date.addBusinessDays", "args": [5, 1.5]}', 'date.R18'),
    ]) {
      expect(respond(request)['error'], containsPair('rule', rule));
    }
  });

  test('a missing argument is a crash', () {
    expect(respond('{"fn": "cpf.isValid"}').keys, ['crash']);
  });

  test('a line ends at the newline only', () async {
    final chunks = Stream.fromIterable(['a\rb', '\r\nc\n', '\nd']);
    expect(await splitLines(chunks).toList(), ['a\rb\r', 'c', '', 'd']);
    expect(await splitLines(Stream.fromIterable(['a\n'])).toList(), ['a']);
  });
}
