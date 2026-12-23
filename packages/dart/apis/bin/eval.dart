// Eval program for conformance (tools/conformance/PROTOCOL.md): one JSON
// request per stdin line, one JSON response per stdout line.
import 'dart:convert';
import 'dart:io';

import 'package:brasil_interface_apis/src/respond.dart';

Future<void> main() async {
  await for (final line in splitLines(stdin.transform(utf8.decoder))) {
    if (line.trim().isEmpty) continue;
    stdout.write('${jsonEncode(await respond(line))}\n');
  }
}
