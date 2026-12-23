// Helpers shared by the BCB test files: a local HTTP server, the error of a
// call, and a transport that refuses every request, so no test reaches a live
// service.
import 'dart:async';
import 'dart:io';

import 'package:brasil_interface_apis/src/errors.dart';
import 'package:test/test.dart';

/// Answers every request on a local port with [status] and [body], and keeps
/// the request targets it got.
Future<({Uri url, List<String> targets})> serve({
  int status = 200,
  String body = '{"value":[]}',
}) async {
  final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
  final targets = <String>[];
  server.listen((request) {
    targets.add(request.uri.toString());
    request.response.statusCode = status;
    request.response.write(body);
    unawaited(request.response.close());
  });
  addTearDown(() => server.close(force: true));
  return (url: Uri.parse('http://127.0.0.1:${server.port}'), targets: targets);
}

/// The error of a call that fails, or a failure of the test.
Future<BrasilInterfaceApiException> failure(Future<Object?> call) async {
  try {
    await call;
  } on BrasilInterfaceApiException catch (e) {
    return e;
  }
  fail('the call did not fail');
}

/// A transport that records the URL and refuses the request, so no test
/// reaches a live service.
final class Refusing implements HttpClient {
  final List<Uri> urls = [];

  @override
  Future<HttpClientRequest> getUrl(Uri url) {
    urls.add(url);
    return Future.error(const SocketException('stub: no network in tests'));
  }

  @override
  void close({bool force = false}) {}

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}
