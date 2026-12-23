// The eval program's request handler (tools/conformance/PROTOCOL.md): one JSON
// request line in, one response map out. Only BrasilInterfaceApiException
// becomes `error`; anything else is `crash`.
import 'dart:convert';

import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/generated/registry.dart';

/// The protocol's kind name, for example `invalid_input` for
/// `ErrorKind.invalidInput`.
String _kindName(ErrorKind kind) => kind.name.replaceAllMapped(
  RegExp('[A-Z]'),
  (m) => '_${m.group(0)!.toLowerCase()}',
);

/// The response to one request [line]. A `retryAfter` is in whole seconds.
Future<Map<String, Object?>> respond(String line) async {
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
    return {'returns': await registry[fn]!(args, Options(fn, options))};
  } on BrasilInterfaceApiException catch (e) {
    final wait = e.retryAfter;
    return {
      'error': {
        'kind': _kindName(e.kind),
        'function': e.function,
        'message': e.message,
        'rule': e.rule,
        'field': e.field,
        if (wait != null) 'retryAfter': (wait.inMilliseconds / 1000).round(),
      },
    };
  } on Object catch (e, st) {
    return {'crash': '$e\n$st'};
  }
}
