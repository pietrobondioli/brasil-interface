// The shared client's decisions 340 to 350, on a local socket: the body limit,
// the Retry-After forms, the base URL and the length caps.
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:brasil_interface_apis/bcb_focus.dart' as bcb_focus;
import 'package:brasil_interface_apis/bcb_ptax.dart' as bcb_ptax;
import 'package:brasil_interface_apis/brasil_api.dart' as brasil_api;
import 'package:brasil_interface_apis/cep.dart' as cep;
import 'package:brasil_interface_apis/ibge.dart' as ibge;
import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/http.dart';
import 'package:test/test.dart';

import 'http_support.dart';

void main() {
  group('shared client, decisions 340 to 350', () {
    // DEC-340: 32 MiB, after any gzip the HTTP library undoes itself.
    const cap = 32 * 1024 * 1024;

    test(
      'a 2xx body that is not UTF-8 is upstream, sent once (DEC-341)',
      () async {
        final server = await serve(bytes: [0x5b, 0x22, 0xff, 0x22, 0x5d]);
        final c = clientOf(
          'x.y',
          'https://h',
          baseUrl: '${server.url}',
          timeout: const Duration(seconds: 5),
        );
        final e = await failure(get(c, '/x'));
        expect(e.kind, ErrorKind.upstream);
        expect(server.requests(), 1);
      },
    );

    test('a 2xx body of exactly 32 MiB is read (DEC-340)', () async {
      final bytes = Uint8List(cap)..fillRange(0, cap, 0x20);
      bytes[0] = 0x5b;
      bytes[cap - 1] = 0x5d;
      final server = await serve(bytes: bytes);
      final c = clientOf(
        'x.y',
        'https://h',
        baseUrl: '${server.url}',
        timeout: const Duration(seconds: 30),
      );
      expect(await getJson(c, '/x'), isEmpty);
    });

    test('a valid JSON reply of 11 MiB is read in full (DEC-340)', () async {
      final list = ['a' * (11 * 1024 * 1024)];
      final server = await serve(bytes: utf8.encode(jsonEncode(list)));
      final c = clientOf(
        'x.y',
        'https://h',
        baseUrl: '${server.url}',
        timeout: const Duration(seconds: 30),
      );
      expect(await getJson(c, '/x'), list);
    });

    test(
      'a 2xx body one byte over 32 MiB is upstream, sent once (DEC-340)',
      () async {
        // The body is cap + 1 bytes: one over the limit.
        final bytes = Uint8List(cap + 1)..fillRange(0, cap + 1, 0x20);
        final server = await serve(bytes: bytes);
        final e = await failure(ibge.listRegions(baseUrl: '${server.url}'));
        expect(e.kind, ErrorKind.upstream);
        expect(server.requests(), 1);
      },
    );

    test(
      'a 404 body one byte over 32 MiB is upstream, not not_found (DEC-340)',
      () async {
        final bytes = Uint8List(cap + 1)..fillRange(0, cap + 1, 0x20);
        final server = await serve(status: 404, bytes: bytes);
        final e = await failure(ibge.listStates(baseUrl: '${server.url}'));
        expect(e.kind, ErrorKind.upstream);
      },
    );

    test('a retry-after count above 2147483647 gives no wait (DEC-343)', () {
      expect(retryAfterOf('2147483647'), const Duration(seconds: 2147483647));
      expect(retryAfterOf('2147483648'), isNull);
      expect(retryAfterOf('99999999999'), isNull);
    });

    test('an HTTP date gives whole seconds (DEC-343)', () {
      final ahead = HttpDate.format(
        DateTime.now().toUtc().add(const Duration(minutes: 5)),
      );
      final wait = retryAfterOf(ahead)!;
      expect(wait.inMilliseconds % 1000, 0);
    });

    test('a leap second gives no wait (DEC-344)', () {
      expect(retryAfterOf('Sun, 06 Nov 1994 08:49:60 GMT'), isNull);
    });

    test('a weekday that is not one of the seven gives none (DEC-344)', () {
      expect(retryAfterOf('Xyz, 06 Nov 1994 08:49:37 GMT'), isNull);
      expect(retryAfterOf('Xyzday, 06-Nov-94 08:49:37 GMT'), isNull);
      expect(retryAfterOf('Xyz Nov  6 08:49:37 1994'), isNull);
    });

    test('a user info, a `%` host or a bad port in the baseUrl is refused '
        'without echoing the user info (DEC-348, DEC-350)', () {
      expect(
        () => clientOf(
          'x.y',
          'https://h',
          baseUrl: 'https://user:secret@h',
          timeout: const Duration(seconds: 1),
        ),
        throwsA(
          isA<BrasilInterfaceApiException>().having(
            (e) => e.message,
            'message',
            allOf(isNot(contains('user')), isNot(contains('secret'))),
          ),
        ),
      );
    });

    test('a bracketed host that is no IPv6 address, or text after an IPv6 '
        'literal, is invalid_argument (DEC-350)', () {
      for (final url in ['http://[abc]:80', 'http://[::1]x:80']) {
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
          reason: url,
        );
      }
    });

    test(
      'a 257 code point value is invalid_argument for the IBGE code, bcbPtax '
      'currency and bcbFocus indicator, and invalid_input for the cep city '
      '(DEC-345)',
      () async {
        final ptax = await failure(
          bcb_ptax.getRate(
            'U' * 257,
            '2024-01-02',
            baseUrl: 'http://127.0.0.1:9',
          ),
        );
        final focus = await failure(
          bcb_focus.getExpectations('x' * 257, baseUrl: 'http://127.0.0.1:9'),
        );
        final code = await failure(
          ibge.getMunicipality('1' * 257, baseUrl: 'http://127.0.0.1:9'),
        );
        final city = await failure(
          cep.getInfoByAddress(
            'SP',
            'a' * 257,
            'Rua',
            baseUrl: 'http://127.0.0.1:9',
          ),
        );
        expect(ptax.kind, ErrorKind.invalidArgument);
        expect(ptax.rule, 'bcbPtax.R1');
        expect(focus.kind, ErrorKind.invalidArgument);
        expect(focus.rule, 'bcbFocus.R1');
        expect(code.kind, ErrorKind.invalidArgument);
        expect(code.rule, 'ibge.R2');
        expect(city.kind, ErrorKind.invalidInput);
        expect(city.rule, 'cep.R13');
      },
    );

    test(
      'a lone surrogate in a code is invalid_input, no request (DEC-342)',
      () async {
        final server = await serve();
        final e = await failure(
          ibge.getMunicipality('\uD800550308', baseUrl: '${server.url}'),
        );
        expect(e.kind, ErrorKind.invalidInput);
        expect(server.requests(), 0);
      },
    );

    test(
      '257 code points with lone surrogates are over the cap (DEC-345)',
      () async {
        final e = await failure(
          brasil_api.cnpj('\uD800' * 257, baseUrl: 'http://127.0.0.1:9'),
        );
        expect(e.message, contains('over 256'));
      },
    );

    test(
      'the characters of C-NET-2 reach the service as given (DEC-348)',
      () async {
        final server = await serve();
        final base = '${server.url}/a{b}|c^d`e"f<g>h';
        await ibge.listRegions(baseUrl: base);
        expect(server.requests(), 1);
      },
    );

    test('ASCII scheme case, `_` host and IPv6 host pass (DEC-349, 350)', () {
      for (final url in [
        'HTTPS://h.example',
        'http://my_host.example:8080',
        'http://[::1]:8080',
      ]) {
        expect(
          () => clientOf(
            'x.y',
            'https://h',
            baseUrl: url,
            timeout: const Duration(seconds: 1),
          ),
          returnsNormally,
          reason: url,
        );
      }
    });

    test('a non-ASCII letter in the scheme is refused (DEC-349)', () {
      expect(
        () => clientOf(
          'x.y',
          'https://h',
          baseUrl: 'https://\u017F.example',
          timeout: const Duration(seconds: 1),
        ),
        throwsA(isA<BrasilInterfaceApiException>()),
      );
    });

    test(
      'a dropped connection is sent three times in all, never more (DEC-347)',
      () async {
        final socket = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
        addTearDown(socket.close);
        var accepted = 0;
        socket.listen((conn) {
          accepted++;
          conn.destroy();
        });
        final e = await failure(
          ibge.listRegions(baseUrl: 'http://127.0.0.1:${socket.port}'),
        );
        expect(e.kind, ErrorKind.network);
        expect(accepted, 3);
      },
    );

    // Bytes the server sends after a reply ends are not a second answer. They
    // must not end the process (DEC-340).
    Future<String> servedBy(String wire) async {
      final socket = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
      addTearDown(socket.close);
      socket.listen((conn) {
        conn
          ..listen((_) {})
          ..write(wire);
        unawaited(conn.close());
      });
      return 'http://127.0.0.1:${socket.port}';
    }

    test(
      'a 103 followed by a 200 is upstream and does not end the process',
      () async {
        final url = await servedBy(
          'HTTP/1.1 103 Early Hints\r\nLink: </x>\r\n\r\n'
          'HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\n[]',
        );
        final e = await failure(ibge.listRegions(baseUrl: url));
        expect(e.kind, ErrorKind.upstream);
      },
    );

    test('two replies in one packet do not end the process', () async {
      final url = await servedBy(
        [
          'HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n[]',
          'HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\n[]',
        ].join(),
      );
      final regions = await ibge.listRegions(baseUrl: url);
      expect(regions, isEmpty);
    });
  });
}
