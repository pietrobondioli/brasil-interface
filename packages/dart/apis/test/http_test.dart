// The client against raw replies from a local socket: what the replay fixtures
// cannot show (refused connections, truncated bodies, timeouts, the default
// host). The other cases, retries included, run in conformance_test.dart.
import 'dart:async';
import 'dart:io';

import 'package:brasil_interface_apis/bcb_sgs.dart' as bcb_sgs;
import 'package:brasil_interface_apis/ibge.dart' as ibge;
import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/http.dart';
import 'package:test/test.dart';

/// Answers every request on a local port: [status] with [headers] and [body],
/// and counts the requests it got.
Future<({Uri url, int Function() requests})> _serve({
  int status = 200,
  Map<String, String> headers = const {},
  String body = '[]',
}) async {
  final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
  var count = 0;
  server.listen((request) {
    count++;
    request.response.statusCode = status;
    headers.forEach(request.response.headers.set);
    request.response.write(body);
    unawaited(request.response.close());
  });
  addTearDown(() => server.close(force: true));
  return (
    url: Uri.parse('http://127.0.0.1:${server.port}'),
    requests: () => count,
  );
}

/// The state of a call that fails: its error, or a failure of the test.
Future<BrasilInterfaceApiException> _failure(Future<Object?> call) async {
  try {
    await call;
  } on BrasilInterfaceApiException catch (e) {
    return e;
  }
  fail('the call did not fail');
}

void main() {
  group('clientOf', () {
    test('takes the defaults and drops one final slash', () {
      final c = clientOf(
        'x.y',
        'https://host/',
        timeout: const Duration(seconds: 3),
      );
      expect(c.baseUrl, 'https://host');
      expect(c.userAgent, 'brasil-interface/0.1.0');
      expect(c.timeout, const Duration(seconds: 3));
    });

    for (final url in ['https://', 'https:host', 'https:///host', 'h', ':']) {
      test('refuses the baseUrl "$url"', () {
        expect(
          () => clientOf(
            'x.y',
            'https://h',
            baseUrl: url,
            timeout: const Duration(seconds: 1),
          ),
          throwsA(
            isA<BrasilInterfaceApiException>().having(
              (e) => e.kind,
              'kind',
              ErrorKind.invalidArgument,
            ),
          ),
        );
      });
    }

    test('refuses a timeout of 0 or less', () {
      expect(
        () => clientOf('x.y', 'https://h', timeout: Duration.zero),
        throwsA(
          isA<BrasilInterfaceApiException>().having(
            (e) => e.kind,
            'kind',
            ErrorKind.invalidArgument,
          ),
        ),
      );
    });

    test('clamps a very long timeout', () {
      final c = clientOf(
        'x.y',
        'https://h',
        timeout: const Duration(days: 9999),
      );
      expect(c.timeout, const Duration(milliseconds: 2147483647));
    });
  });

  group('Retry-After on 429', () {
    Future<BrasilInterfaceApiException> limited(String header) async {
      final server = await _serve(
        status: 429,
        headers: {'retry-after': header},
      );
      return await _failure(
        bcb_sgs.getSeries(
          433,
          '2024-01-01',
          '2024-01-02',
          baseUrl: '${server.url}',
        ),
      );
    }

    test('seconds', () async {
      final e = await limited('7');
      expect(e.kind, ErrorKind.rateLimited);
      expect(e.retryAfter, const Duration(seconds: 7));
    });

    test('a future HTTP date', () async {
      final date = HttpDate.format(
        DateTime.now().add(const Duration(hours: 1)),
      );
      final e = await limited(date);
      expect(e.retryAfter!.inMinutes, closeTo(60, 2));
    });

    test('a past HTTP date gives zero', () async {
      final e = await limited('Wed, 21 Oct 2015 07:28:00 GMT');
      expect(e.retryAfter, Duration.zero);
    });

    test('a date that does not parse gives none', () async {
      expect(
        (await limited('Mon, 01 Xyz 2020 00:00:00 GMT')).retryAfter,
        isNull,
      );
    });

    test('text in neither form gives none', () async {
      expect((await limited('soon')).retryAfter, isNull);
    });

    test('an absent header gives none', () async {
      final server = await _serve(status: 429);
      final e = await _failure(ibge.listStates(baseUrl: '${server.url}'));
      expect(e.kind, ErrorKind.rateLimited);
      expect(e.retryAfter, isNull);
    });
  });

  group('replies', () {
    test('a 3xx is upstream, and the redirect is not followed', () async {
      final target = await _serve();
      final server = await _serve(
        status: 302,
        headers: {'location': '${target.url}/elsewhere'},
      );
      final e = await _failure(ibge.listRegions(baseUrl: '${server.url}'));
      expect(e.kind, ErrorKind.upstream);
      expect(server.requests(), 1);
      expect(target.requests(), 0);
    });

    test('a 4xx other than 404 and 429 is upstream, with no retry', () async {
      final server = await _serve(status: 400);
      final e = await _failure(ibge.listRegions(baseUrl: '${server.url}'));
      expect(e.kind, ErrorKind.upstream);
      expect(server.requests(), 1);
    });

    test('a 404 on a list is not_found', () async {
      final server = await _serve(status: 404);
      final e = await _failure(ibge.listStates(baseUrl: '${server.url}'));
      expect(e.kind, ErrorKind.notFound);
    });

    test('a 503 is retried twice, then upstream', () async {
      final server = await _serve(status: 503);
      final e = await _failure(ibge.listStates(baseUrl: '${server.url}'));
      expect(e.kind, ErrorKind.upstream);
      expect(server.requests(), 3);
    });

    test('a body that is not JSON is a shape error', () async {
      final server = await _serve(body: 'not json');
      final e = await _failure(ibge.listStates(baseUrl: '${server.url}'));
      expect(e.kind, ErrorKind.upstream);
    });

    test('a body cut short is a network error after two retries', () async {
      final socket = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
      var connections = 0;
      socket.listen((client) {
        connections++;
        // Promises 100 bytes, sends 2, then closes.
        client
          ..listen((_) {}, onDone: () {}, onError: (_) {})
          ..write('HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n[]');
        unawaited(client.flush().then((_) => client.close()));
      });
      addTearDown(socket.close);
      final e = await _failure(
        ibge.listStates(baseUrl: 'http://127.0.0.1:${socket.port}'),
      );
      expect(e.kind, ErrorKind.network);
      expect(connections, 3);
    });

    test('a refused connection is a network error', () async {
      final free = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
      final port = free.port;
      await free.close();
      final e = await _failure(
        ibge.listRegions(baseUrl: 'http://127.0.0.1:$port'),
      );
      expect(e.kind, ErrorKind.network);
    });

    test('a request past its timeout is a timeout', () async {
      final socket = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
      addTearDown(socket.close);
      // Accepts and never answers.
      socket.listen((client) {
        client.listen((_) {}, onError: (_) {});
      });
      final e = await _failure(
        ibge.listRegions(
          baseUrl: 'http://127.0.0.1:${socket.port}',
          timeout: const Duration(milliseconds: 100),
        ),
      );
      expect(e.kind, ErrorKind.timeout);
    });
  });

  group('the default host', () {
    // The stubbed transport records the URL and refuses the request, so no
    // test reaches a live service.
    test('bcbSgs.getSeries uses api.bcb.gov.br', () async {
      final stub = _Refusing();
      final e = await _failure(
        HttpOverrides.runZoned(
          () => bcb_sgs.getSeries(433, '2024-01-01', '2024-01-01'),
          createHttpClient: (_) => stub,
        ),
      );
      expect(e.kind, ErrorKind.network);
      expect(
        stub.urls.first.toString(),
        startsWith('https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados'),
      );
    });

    test('ibge.listStates uses servicodados.ibge.gov.br', () async {
      final stub = _Refusing();
      await _failure(
        HttpOverrides.runZoned(ibge.listStates, createHttpClient: (_) => stub),
      );
      expect(
        stub.urls.first.toString(),
        'https://servicodados.ibge.gov.br/api/v1/localidades/estados',
      );
    });
  });
}

/// A transport that records each URL and refuses it.
final class _Refusing implements HttpClient {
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
