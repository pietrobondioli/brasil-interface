// The client against raw replies from a local socket: what the replay fixtures
// cannot show (refused connections, truncated bodies, timeouts, the default
// host). The other cases, retries included, run in conformance_test.dart.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:brasil_interface_apis/bcb_sgs.dart' as bcb_sgs;
import 'package:brasil_interface_apis/ibge.dart' as ibge;
import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/http.dart';
import 'package:test/test.dart';

import 'http_support.dart';

/// Answers each connection on a local port with [reply], as raw bytes, after
/// reading and dropping the request. The connection closes after the reply,
/// unless [hold] keeps it open.
Future<({Uri url, int Function() connections})> _raw(
  String reply, {
  bool hold = false,
}) async {
  final server = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
  final sockets = <Socket>[];
  var count = 0;
  server.listen((socket) {
    count++;
    sockets.add(socket);
    socket
      ..listen((_) {}, onError: (_) {})
      ..write(reply);
    if (!hold) unawaited(socket.flush().then((_) => socket.close()));
  });
  addTearDown(() {
    for (final socket in sockets) {
      socket.destroy();
    }
    return server.close();
  });
  return (
    url: Uri.parse('http://127.0.0.1:${server.port}'),
    connections: () => count,
  );
}

const _days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const _longDays = [
  'Monday',
  'Tuesday',
  'Wednesday',
  'Thursday',
  'Friday',
  'Saturday',
  'Sunday',
];
const _months = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', //
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', //
];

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

    for (final url in [
      'https://',
      'https:host',
      'https:///host',
      'h',
      ':',
      'https://h?',
      'https://h#',
      'https://h/p?q',
      'https://h/#',
      r'https://h\x',
      'https://user:secret@h',
      'https://h%41',
      'https://h:',
      'https://h:0',
      'https://h:08080',
      'https://h:65536',
      'https://h/a/../b',
      'https://h/./b',
      'https://h/%2e%2E/b',
      'https://h/a/..',
    ]) {
      test('refuses the baseUrl "$url"', () {
        expect(
          () => clientOf(
            'x.y',
            'https://h',
            baseUrl: url,
            timeout: const Duration(seconds: 1),
          ),
          throwsA(
            isA<BrasilInterfaceApiException>()
                .having((e) => e.kind, 'kind', ErrorKind.invalidArgument)
                .having((e) => e.field, 'field', 'baseUrl'),
          ),
        );
      });
    }

    test('refuses a timeout of 0 or less', () {
      expect(
        () => clientOf('x.y', 'https://h', timeout: Duration.zero),
        throwsA(
          isA<BrasilInterfaceApiException>()
              .having((e) => e.kind, 'kind', ErrorKind.invalidArgument)
              .having((e) => e.field, 'field', 'timeout'),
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

  group('retryAfterOf', () {
    test('reads seconds, without the spaces and tabs around them', () {
      expect(retryAfterOf(' \t7 \t'), const Duration(seconds: 7));
      expect(retryAfterOf('0'), Duration.zero);
    });

    test('a past date in each of the three forms gives zero', () {
      for (final date in [
        'Sun, 06 Nov 1994 08:49:37 GMT',
        'Sunday, 06-Nov-94 08:49:37 GMT',
        'Sun Nov  6 08:49:37 1994',
      ]) {
        expect(retryAfterOf(date), Duration.zero, reason: date);
      }
    });

    test('a date ten days ahead gives about ten days, in each form', () {
      String two(int n) => n.toString().padLeft(2, '0');
      final at = DateTime.now().toUtc().add(const Duration(days: 10));
      final day = two(at.day);
      final month = _months[at.month - 1];
      final clock = '${two(at.hour)}:${two(at.minute)}:${two(at.second)}';
      final short = _days[at.weekday - 1];
      final long = _longDays[at.weekday - 1];
      final asctime = at.day.toString().padLeft(2);
      final forms = [
        '$short, $day $month ${at.year} $clock GMT',
        '$long, $day-$month-${two(at.year % 100)} $clock GMT',
        '$short $month $asctime $clock ${at.year}',
      ];
      for (final date in forms) {
        expect(
          retryAfterOf(date)!.inSeconds,
          closeTo(10 * 86400, 120),
          reason: date,
        );
      }
    });

    test('a date 30 s ahead is 30 whole seconds, rounded up (C-NET-3)', () {
      String two(int n) => n.toString().padLeft(2, '0');
      // 0.8 s into the second: 29.2 s to the date.
      // Rounded up that is 30, rounded down 29.
      final now = DateTime.utc(2030, 1, 1, 12, 0, 0, 800);
      final at = now.add(const Duration(seconds: 30));
      final clock = '${two(at.hour)}:${two(at.minute)}:${two(at.second)}';
      final header =
          '${_days[at.weekday - 1]}, ${two(at.day)} ${_months[at.month - 1]} '
          '${at.year} $clock GMT';
      expect(retryAfterOf(header, now: now), const Duration(seconds: 30));
    });

    test('a year 0000 date is no date (C-NET-3)', () {
      expect(retryAfterOf('Sun, 06 Nov 0000 08:49:37 GMT'), isNull);
    });

    test('a date that does not exist gives none', () {
      expect(retryAfterOf('Sun, 31 Feb 2027 08:49:37 GMT'), isNull);
      expect(retryAfterOf('Sun, 06 Nov 1994 25:00:00 GMT'), isNull);
      expect(retryAfterOf('Sun, 06 Xyz 1994 08:49:37 GMT'), isNull);
    });

    test('text in neither form gives none', () {
      for (final text in ['', 'soon', '7 seconds', '-1']) {
        expect(retryAfterOf(text), isNull, reason: text);
      }
    });
  });

  group('Retry-After on 429', () {
    Future<BrasilInterfaceApiException> limited(String header) async {
      final server = await serve(status: 429, headers: {'retry-after': header});
      return await failure(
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
      final server = await serve(status: 429);
      final e = await failure(ibge.listStates(baseUrl: '${server.url}'));
      expect(e.kind, ErrorKind.rateLimited);
      expect(e.retryAfter, isNull);
    });
  });

  group('replies', () {
    test('a 3xx is upstream, and the redirect is not followed', () async {
      final target = await serve();
      final server = await serve(
        status: 302,
        headers: {'location': '${target.url}/elsewhere'},
      );
      final e = await failure(ibge.listRegions(baseUrl: '${server.url}'));
      expect(e.kind, ErrorKind.upstream);
      expect(server.requests(), 1);
      expect(target.requests(), 0);
    });

    test('a 4xx other than 404 and 429 is upstream, with no retry', () async {
      final server = await serve(status: 400);
      final e = await failure(ibge.listRegions(baseUrl: '${server.url}'));
      expect(e.kind, ErrorKind.upstream);
      expect(server.requests(), 1);
    });

    test('a 404 on a list is not_found', () async {
      final server = await serve(status: 404);
      final e = await failure(ibge.listStates(baseUrl: '${server.url}'));
      expect(e.kind, ErrorKind.notFound);
    });

    test('a 503 is retried twice, then upstream', () async {
      final server = await serve(status: 503);
      final e = await failure(ibge.listStates(baseUrl: '${server.url}'));
      expect(e.kind, ErrorKind.upstream);
      expect(server.requests(), 3);
    });

    test('a body that is not JSON is a shape error', () async {
      final server = await serve(body: 'not json');
      final e = await failure(ibge.listStates(baseUrl: '${server.url}'));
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
      final e = await failure(
        ibge.listStates(baseUrl: 'http://127.0.0.1:${socket.port}'),
      );
      expect(e.kind, ErrorKind.network);
      expect(connections, 3);
    });

    test(
      'a 429 with two Retry-After headers gives no wait (DEC-343)',
      () async {
        final server = await _raw(
          'HTTP/1.1 429 Too Many Requests\r\n'
          'Retry-After: 5\r\nRetry-After: 7\r\nContent-Length: 0\r\n\r\n',
        );
        final e = await failure(ibge.listStates(baseUrl: '${server.url}'));
        expect(e.kind, ErrorKind.rateLimited);
        expect(e.retryAfter, isNull);
      },
    );

    test('a 429 whose body stalls is decided by its status at once', () async {
      final server = await _raw(
        'HTTP/1.1 429 Too Many Requests\r\nRetry-After: 3\r\n'
        'Content-Length: 100\r\n\r\n[',
        hold: true,
      );
      final clock = Stopwatch()..start();
      final e = await failure(
        ibge.listStates(
          baseUrl: '${server.url}',
          timeout: const Duration(seconds: 3),
        ),
      );
      expect(e.kind, ErrorKind.rateLimited);
      expect(e.retryAfter, const Duration(seconds: 3));
      expect(clock.elapsed, lessThan(const Duration(seconds: 2)));
    });

    test(
      'a 500 whose body stalls is upstream at once, with no retry',
      () async {
        final server = await _raw(
          'HTTP/1.1 500 Internal Server Error\r\n'
          'Content-Length: 100\r\n\r\n[',
          hold: true,
        );
        final clock = Stopwatch()..start();
        final e = await failure(
          ibge.listStates(
            baseUrl: '${server.url}',
            timeout: const Duration(seconds: 3),
          ),
        );
        expect(e.kind, ErrorKind.upstream);
        expect(server.connections(), 1);
        expect(clock.elapsed, lessThan(const Duration(seconds: 2)));
      },
    );

    test('a chunked body without its last chunk is a network error', () async {
      final server = await _raw(
        'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n2\r\n[]\r\n',
      );
      final e = await failure(ibge.listStates(baseUrl: '${server.url}'));
      expect(e.kind, ErrorKind.network);
      expect(server.connections(), 3);
    });

    test(
      'a byte order mark is kept, so the body is upstream (DEC-341)',
      () async {
        final server = await serve(
          bytes: [0xef, 0xbb, 0xbf, ...utf8.encode('[]')],
        );
        final e = await failure(ibge.listStates(baseUrl: '${server.url}'));
        expect(e.kind, ErrorKind.upstream);
        expect(server.requests(), 1);
      },
    );

    test('a refused connection is a network error', () async {
      final free = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
      final port = free.port;
      await free.close();
      final e = await failure(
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
      final e = await failure(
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
      final e = await failure(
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
      await failure(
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
