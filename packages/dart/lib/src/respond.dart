// The eval program's request handler (tools/conformance/PROTOCOL.md): one JSON
// request line in, one response map out. Only BrasilInterfaceException becomes
// `error`; anything else is `crash`.
import 'dart:convert';

import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/registry.dart';

/// The protocol's kind name, for example `invalid_input` for
/// `ErrorKind.invalidInput`.
String _kindName(ErrorKind kind) => kind.name.replaceAllMapped(
  RegExp('[A-Z]'),
  (m) => '_${m.group(0)!.toLowerCase()}',
);

/// The response to one request [line].
Map<String, Object?> respond(String line) {
  try {
    final req = jsonDecode(line) as Map<String, Object?>;
    final fn = req['fn']! as String;
    final keys = declared[fn];
    if (keys == null) return {'crash': 'unknown function: $fn'};
    final args = (req['args'] as List<Object?>?) ?? const <Object?>[];
    // null options mean that none is given (C-OPT-2)
    final options = req['options'] ?? const <String, Object?>{};
    if (options is! Map<String, Object?>) {
      throw badArgument(
        fn,
        'options',
        'C-OPT-1',
        'options must be a JSON object',
      );
    }
    for (final key in options.keys) {
      if (!keys.contains(key)) {
        throw badArgument(fn, key, 'C-OPT-1', 'unknown option $key');
      }
    }
    return {'returns': registry[fn]!(args, Options(fn, options))};
  } on BrasilInterfaceException catch (e) {
    return {
      'error': {
        'kind': _kindName(e.kind),
        'function': e.function,
        'message': e.message,
        'rule': e.rule,
        'field': e.field,
      },
    };
  } on Object catch (e, st) {
    return {'crash': '$e\n$st'};
  }
}
