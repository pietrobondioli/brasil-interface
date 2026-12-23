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

/// The call. An argument that is not text goes as the empty text, which every
/// function refuses, so an error of an option or of another argument still
/// comes first (C-SIG-12). [unsent] names the arguments that already went so.
Object? _send(
  String fn,
  List<Object?> args,
  Options options, [
  List<String> unsent = const [],
]) {
  try {
    return registry[fn]!(args, options);
  } on NotText catch (refusal) {
    final names = [...unsent, params[fn]![refusal.index]];
    final sent = [...args]..[refusal.index] = '';
    try {
      _send(fn, sent, options, names);
    } on BrasilInterfaceException catch (e) {
      if (e.field != null && !names.contains(e.field)) rethrow;
    }
    rethrow;
  }
}

/// The response to one request [line].
Map<String, Object?> respond(String line) {
  try {
    final req = jsonDecode(line) as Map<String, Object?>;
    final fn = req['fn']! as String;
    final keys = declared[fn];
    if (keys == null) return {'crash': 'unknown function: $fn'};
    final args = (req['args'] as List<Object?>?) ?? const <Object?>[];
    final takes = params[fn]!.length;
    if (args.length > takes) {
      return {'refused': '$fn takes $takes arguments, got ${args.length}'};
    }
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
    return {'returns': _send(fn, args, Options(fn, options))};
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
  } on NotText catch (e) {
    return {'refused': '$e'};
  } on Object catch (e, st) {
    return {'crash': '$e\n$st'};
  }
}

/// The lines of [chunks], split at the newline only: `LineSplitter` also ends a
/// line at a CR, which is part of it (DEC-336).
Stream<String> splitLines(Stream<String> chunks) async* {
  var rest = '';
  await for (final chunk in chunks) {
    final lines = '$rest$chunk'.split('\n');
    rest = lines.removeLast();
    yield* Stream.fromIterable(lines);
  }
  if (rest.isNotEmpty) yield rest;
}
