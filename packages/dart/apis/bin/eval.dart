// Eval program for conformance (tools/conformance/PROTOCOL.md): one JSON
// request per stdin line, one JSON response per stdout line.
import 'dart:convert';
import 'dart:io';

import 'package:brasil_interface_apis/src/respond.dart';

Future<void> main() async {
  final lines = stdin.transform(utf8.decoder).transform(const LineSplitter());
  await for (final line in lines) {
    if (line.trim().isEmpty) continue;
    stdout.write('${jsonEncode(await respond(line))}\n');
  }
}
