// Helpers shared by the HTTP tests: a local server that answers with a fixed
// reply, and the state of a call that fails.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:brasil_interface_apis/src/errors.dart';
import 'package:test/test.dart';

/// Answers every request on a local port: [status] with [headers] and [body],
/// and counts the requests it got.
Future<({Uri url, int Function() requests})> serve({
  int status = 200,
  Map<String, String> headers = const {},
  String body = '[]',
  List<int>? bytes,
}) async {
  final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
  var count = 0;
  server.listen((request) {
    count++;
    request.response.statusCode = status;
    headers.forEach(request.response.headers.set);
    request.response.add(bytes ?? utf8.encode(body));
    unawaited(request.response.close());
  });
  addTearDown(() => server.close(force: true));
  return (
    url: Uri.parse('http://127.0.0.1:${server.port}'),
    requests: () => count,
  );
}

/// The state of a call that fails: its error, or a failure of the test.
Future<BrasilInterfaceApiException> failure(Future<Object?> call) async {
  try {
    await call;
  } on BrasilInterfaceApiException catch (e) {
    return e;
  }
  fail('the call did not fail');
}
