// Eval program for conformance (tools/conformance/PROTOCOL.md): one JSON request per stdin line,
// one JSON response per stdout line. Only BrasilInterfaceException becomes `error`; anything else
// is `crash`.
import 'dart:convert';
import 'dart:io';

import 'package:brasil_interface/cpf.dart'
    show BrasilInterfaceException, ErrorKind;

import 'generated/registry.dart';

/// The protocol's kind name, for example `invalid_input` for `ErrorKind.invalidInput`.
String _kindName(ErrorKind kind) => kind.name.replaceAllMapped(
  RegExp('[A-Z]'),
  (m) => '_${m.group(0)!.toLowerCase()}',
);

Map<String, Object?> _respond(String line) {
  try {
    final req = jsonDecode(line) as Map<String, Object?>;
    final fn = req['fn'] as String;
    final call = registry[fn];
    if (call == null) return {'crash': 'unknown function: $fn'};
    final args = (req['args'] as List<Object?>?) ?? const <Object?>[];
    final options =
        (req['options'] as Map<String, Object?>?) ?? const <String, Object?>{};
    return {'returns': call(args, options)};
  } on BrasilInterfaceException catch (e) {
    return {
      'error': {'kind': _kindName(e.kind), 'function': e.function},
    };
  } catch (e, st) {
    return {'crash': '$e\n$st'};
  }
}

Future<void> main() async {
  final lines = stdin.transform(utf8.decoder).transform(const LineSplitter());
  await for (final line in lines) {
    if (line.trim().isEmpty) continue;
    stdout.write('${jsonEncode(_respond(line))}\n');
  }
}
