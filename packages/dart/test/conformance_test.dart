// Every spec case through respond(), the same handler the eval program uses,
// compared the way tools/conformance/run.py compares. Property cases stay with
// the shared runner.
import 'dart:convert';
import 'dart:io';

import 'package:brasil_interface/src/respond.dart';
import 'package:test/test.dart';

/// spec/cases/ in the nearest ancestor of the working directory that has it.
Directory _casesDir() {
  var dir = Directory.current.absolute;
  while (true) {
    final cases = Directory('${dir.path}/spec/cases');
    if (cases.existsSync()) return cases;
    final parent = dir.parent;
    if (parent.path == dir.path) {
      throw StateError('spec/cases/ not found above the package');
    }
    dir = parent;
  }
}

/// The tags of cases this unit does not run (conformance.json, as run.py reads
/// it).
Set<String> _naTags() {
  final conf = jsonDecode(
    File('conformance.json').readAsStringSync(),
  ) as Map<String, Object?>;
  return {for (final t in conf['na_tags']! as List<Object?>) t! as String};
}

/// Every case the unit runs: not a property case, not tagged as n/a.
List<Map<String, Object?>> _loadCases() {
  final naTags = _naTags();
  // Only the core package's files: a split domain has an apis file too (DEC-3).
  final files =
      _casesDir()
          .listSync()
          .whereType<File>()
          .where((f) => f.path.endsWith('.json'))
          .where(
            (f) =>
                (jsonDecode(f.readAsStringSync())
                    as Map<String, Object?>)['package'] ==
                'core',
          )
          .toList()
        ..sort((a, b) => a.path.compareTo(b.path));
  return [
    for (final f in files)
      for (final c
          in (jsonDecode(f.readAsStringSync())
                  as Map<String, Object?>)['cases']!
              as List<Object?>)
        c! as Map<String, Object?>,
  ].where((c) {
    final exp = c['expect']! as Map<String, Object?>;
    final tags = (c['tags'] as List<Object?>?) ?? const <Object?>[];
    return !exp.containsKey('property') && !tags.any(naTags.contains);
  }).toList();
}

/// The response run.py accepts for a case.
Object _wanted(Map<String, Object?> c) {
  final exp = c['expect']! as Map<String, Object?>;
  if (exp.containsKey('error')) {
    final err = exp['error']! as Map<String, Object?>;
    return {
      'error': {
        'kind': err['kind'],
        'function': c['fn'],
        'message': isNotEmpty,
        'rule': isNotEmpty,
        'field': err['kind'] == 'invalid_argument' ? isNotEmpty : isNull,
      },
    };
  }
  if (exp.containsKey('matches')) {
    return {'returns': matches('^(?:${exp['matches']})\$')};
  }
  return {'returns': exp['returns']};
}

void main() {
  group('conformance cases', () {
    for (final c in _loadCases()) {
      test(c['id']! as String, () {
        final request = jsonEncode({
          'fn': c['fn'],
          'args': c['args'],
          'options': c['options'] ?? <String, Object?>{},
        });
        expect(respond(request), equals(_wanted(c)));
      });
    }
  });

  // Bad enum values are tagged bad-option-value, which this unit skips, so
  // these two run in process.
  test('an enum option outside its choices is invalid_argument', () {
    expect(
      respond(
        '{"fn": "ie.isValid", "args": ["123", "SP"], '
        '"options": {"mode": "x"}}',
      ),
      {
        'error': {
          'kind': 'invalid_argument',
          'function': 'ie.isValid',
          'message': isNotEmpty,
          'rule': 'ie.R8',
          'field': 'mode',
        },
      },
    );
    expect(
      respond(
        '{"fn": "currency.convertToWords", "args": ["1"], '
        '"options": {"fourteen": "x"}}',
      ),
      {
        'error': {
          'kind': 'invalid_argument',
          'function': 'currency.convertToWords',
          'message': isNotEmpty,
          'rule': 'currency.R13',
          'field': 'fourteen',
        },
      },
    );
    for (final option in ['gender', 'fourteen']) {
      final rule = option == 'gender' ? 'number.R8' : 'number.R9';
      expect(
        respond(
          '{"fn": "number.convertToWords", "args": ["1"], '
          '"options": {"$option": "x"}}',
        ),
        {
          'error': {
            'kind': 'invalid_argument',
            'function': 'number.convertToWords',
            'message': isNotEmpty,
            'rule': rule,
            'field': option,
          },
        },
      );
    }
    expect(
      respond(
        '{"fn": "vin.isValid", "args": ["1M8GDM9AXKP042788"], '
        '"options": {"mode": "loose"}}',
      ),
      {
        'error': {
          'kind': 'invalid_argument',
          'function': 'vin.isValid',
          'message': isNotEmpty,
          'rule': 'vin.R5',
          'field': 'mode',
        },
      },
    );
    for (final (fn, arg, rule) in [
      ('number.convertToWords', '5', 'number.R1'),
      ('text.capitalize', '5', 'text.R5'),
      ('currency.parse', '100', 'currency.R20'),
      ('date.convertToWords', '20240101', 'date.R21'),
    ]) {
      expect(respond('{"fn": "$fn", "args": [$arg]}'), {
        'error': {
          'kind': 'invalid_input',
          'function': fn,
          'message': isNotEmpty,
          'rule': rule,
          'field': 'value',
        },
      });
    }
  });
}
