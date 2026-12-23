// Every network case through respond(), the same handler the eval program
// uses, against tools/replay/server.py, compared the way
// tools/conformance/run.py compares. Nothing here reaches a live API.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:brasil_interface_apis/src/respond.dart';
import 'package:test/test.dart';

/// The repo root: the nearest ancestor of the working directory with
/// spec/cases.
Directory _root() {
  var dir = Directory.current.absolute;
  while (true) {
    if (Directory('${dir.path}/spec/cases').existsSync()) return dir;
    final parent = dir.parent;
    if (parent.path == dir.path) {
      throw StateError('spec/cases/ not found above the package');
    }
    dir = parent;
  }
}

/// The tags of cases this unit does not run (conformance.json).
Set<String> _naTags() {
  final conf = jsonDecode(
    File('conformance.json').readAsStringSync(),
  ) as Map<String, Object?>;
  return {for (final t in conf['na_tags']! as List<Object?>) t! as String};
}

/// Every network case the unit runs: the spec's and the replay's, not tagged
/// as n/a.
List<Map<String, Object?>> _loadCases() {
  final naTags = _naTags();
  final out = <Map<String, Object?>>[];
  final stems = {
    'spec/cases': [
      'bcbFocus',
      'bcbPtax',
      'bcbSgs',
      'brasilApi',
      'cep.apis',
      'ibge',
    ],
    'tools/replay/cases': ['bcbSgs', 'brasilApi', 'cep', 'ibge'],
  };
  for (final dir in stems.keys) {
    for (final stem in stems[dir]!) {
      final file = File('${_root().path}/$dir/$stem.json');
      final doc = jsonDecode(file.readAsStringSync()) as Map<String, Object?>;
      for (final c in doc['cases']! as List<Object?>) {
        final kase = c! as Map<String, Object?>;
        final tags = (kase['tags'] as List<Object?>?) ?? const <Object?>[];
        if (!tags.any(naTags.contains)) out.add(kase);
      }
    }
  }
  return out;
}

/// The response run.py accepts for a case. A `retryAfter` may differ by a
/// second: the Retry-After date is read a moment after the server wrote it.
void _expectSame(Map<String, Object?> got, Map<String, Object?> c) {
  final exp = c['expect']! as Map<String, Object?>;
  final fn = c['fn'];
  if (exp.containsKey('error')) {
    final want = exp['error']! as Map<String, Object?>;
    final err = got['error']! as Map<String, Object?>;
    expect(err['kind'], want['kind']);
    expect(err['function'], fn);
    expect(err['message'], isNotEmpty);
    expect(err, containsPair('rule', isNotEmpty));
    // invalid_input may name its argument (C-ERR-3).
    expect(
      err,
      containsPair('field', switch (want['kind']) {
        'invalid_argument' => isNotEmpty,
        'invalid_input' => anyOf(isNull, isNotEmpty),
        _ => isNull,
      }),
    );
    // retryAfter counts only when the case names it (tools/conformance/run.py).
    if (want.containsKey('retryAfter')) {
      final wait = want['retryAfter'];
      if (wait is num) {
        expect(err['retryAfter']! as num, closeTo(wait, 2));
      } else {
        expect(err.containsKey('retryAfter'), isFalse);
      }
    }
  } else {
    expect(got, equals({'returns': exp['returns']}));
  }
}

/// One case run to its response and to its unmet-request check.
typedef _Run = ({Map<String, Object?> got, String unmet});

late Process _replay;
late String _url;

Future<_Run> _run(Map<String, Object?> c) async {
  final id = c['id']! as String;
  final fn = c['fn']! as String;
  final key = '$id/${fn.split('.').first}/${c['fixture']}';
  final caseOptions = (c['options'] as Map<String, Object?>?) ?? const {};
  final base = caseOptions['baseUrl'] as String?;
  final slash = base != null && base.endsWith('/') ? '/' : '';
  // A case that must send no request keeps a baseUrl of its own.
  final own = c['fixture'] == 'sem-requisicao' ? caseOptions : null;
  final options = {...caseOptions, 'baseUrl': '$_url/$key$slash', ...?own};
  final got = await respond(
    jsonEncode({'fn': fn, 'args': c['args'], 'options': options}),
  );
  final client = HttpClient();
  final check = await client.getUrl(Uri.parse('$_url/_check/$key'));
  final reply = await check.close();
  final unmet = await reply.transform(utf8.decoder).join();
  client.close();
  return (got: got, unmet: unmet);
}

void main() {
  final cases = _loadCases();
  final runs = <String, Future<_Run>>{};

  setUpAll(() async {
    _replay = await Process.start('python3', [
      '-I',
      '${_root().path}/tools/replay/server.py',
    ]);
    final lines = StreamIterator(
      _replay.stdout.transform(utf8.decoder).transform(const LineSplitter()),
    );
    await lines.moveNext();
    _url = 'http://127.0.0.1:${lines.current.replaceFirst('LISTENING ', '')}';
    // All cases start at once: the retry waits are real, and a test waits only
    // for its own case.
    for (final c in cases) {
      runs[c['id']! as String] = _run(c);
    }
  });

  tearDownAll(() {
    unawaited(_replay.stdin.close());
  });

  group('conformance cases', () {
    for (final c in cases) {
      final id = c['id']! as String;
      test(id, () async {
        final run = await runs[id]!;
        _expectSame(run.got, c);
        expect(run.unmet, isEmpty);
      }, timeout: const Timeout(Duration(seconds: 60)));
    }
  });
}
