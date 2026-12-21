import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:brasil_interface_apis/src/errors.dart';

/// The version in the default `User-Agent` (C-NET-2).
const String version = '0.1.0';

/// The longest timeout the timer takes: the same clamp as the TypeScript
/// package (32-bit milliseconds).
const Duration _longest = Duration(milliseconds: 2147483647);

/// Waits before the first and the second retry (C-NET-3).
const List<Duration> _waits = [Duration(seconds: 1), Duration(seconds: 2)];
final RegExp _urlText = RegExp(r'^[!-~]+$');
// Not only spaces, and no line break, which would start another header.
final RegExp _agentText = RegExp(r'^ *[!-~][ -~]*$');
const List<String> _schemes = ['http', 'https'];
const List<int> _retryStatus = [502, 503, 504];
// A longer number does not fit a Duration, and no server means it.
final RegExp _seconds = RegExp(r'^[0-9]{1,12}$');
final RegExp _httpDate = RegExp(
  '^[A-Z][a-z]{2}, [0-9]{2} [A-Z][a-z]{2} [0-9]{4} '
  r'[0-9]{2}:[0-9]{2}:[0-9]{2} GMT$',
);

/// Where and how one call sends its requests. [fn] is the spec id its errors
/// carry.
final class Client {
  /// Creates the client of one call.
  const new({
    required this.fn,
    required this.baseUrl,
    required this.timeout,
    required this.userAgent,
  });

  /// The spec id of the function.
  final String fn;

  /// The root of the API, without a final `/`.
  final String baseUrl;

  /// The time for each try, body included.
  final Duration timeout;

  /// The `User-Agent` header.
  final String userAgent;
}

/// A reply with a 2xx or 404 status.
final class Reply {
  /// Creates a reply.
  const new({required this.status, required this.text});

  /// The HTTP status.
  final int status;

  /// The body, decoded as UTF-8.
  final String text;
}

/// The client of a call. Throws `invalid_argument` for a timeout of 0 or less,
/// or a [baseUrl] that is not an absolute http(s) URL (C-NET-2); a `null`
/// [baseUrl] or [userAgent] takes the default.
Client clientOf(
  String fn,
  String defaultUrl, {
  required Duration timeout,
  String? baseUrl,
  String? userAgent,
}) {
  if (timeout <= Duration.zero) {
    throw BrasilInterfaceApiException(
      ErrorKind.invalidArgument,
      fn,
      '$fn: timeout must be above 0',
    );
  }
  final url = baseUrl ?? defaultUrl;
  final root = Uri.tryParse(url);
  if (root == null ||
      !_urlText.hasMatch(url) ||
      !_schemes.contains(root.scheme) ||
      root.host.isEmpty ||
      root.port < 1 ||
      root.port > 65535) {
    throw BrasilInterfaceApiException(
      ErrorKind.invalidArgument,
      fn,
      '$fn: baseUrl must be an absolute http or https URL',
    );
  }
  final agent = userAgent ?? 'brasil-interface/$version';
  if (!_agentText.hasMatch(agent)) {
    throw BrasilInterfaceApiException(
      ErrorKind.invalidArgument,
      fn,
      '$fn: userAgent must be printable ASCII',
    );
  }
  return Client(
    fn: fn,
    baseUrl: url.endsWith('/') ? url.substring(0, url.length - 1) : url,
    timeout: timeout > _longest ? _longest : timeout,
    userAgent: agent,
  );
}

/// The wait a `Retry-After` header asks for, or null for a value in neither of
/// its two forms (C-NET-3). A date in the past gives zero.
Duration? _retryAfterOf(String header) {
  if (_seconds.hasMatch(header)) return Duration(seconds: int.parse(header));
  if (!_httpDate.hasMatch(header)) return null;
  try {
    final wait = HttpDate.parse(header).difference(DateTime.now());
    return wait.isNegative ? Duration.zero : wait;
  } on FormatException {
    return null;
  }
}

BrasilInterfaceApiException _error(ErrorKind kind, String fn, String message) {
  return BrasilInterfaceApiException(kind, fn, '$fn: $message');
}

/// A reply body outside the shape the rules give (R12).
BrasilInterfaceApiException mismatch(String fn) {
  return _error(ErrorKind.upstream, fn, 'the reply has an unknown shape');
}

/// One request, with no retry. A 429 raises here; any other status comes back.
Future<Reply> _request(Client c, String path) async {
  final http = HttpClient();
  try {
    return await _exchange(http, c, path).timeout(c.timeout);
  } on BrasilInterfaceApiException {
    rethrow;
  } on TimeoutException {
    throw _error(ErrorKind.timeout, c.fn, 'timeout');
  } on Object {
    throw _error(ErrorKind.network, c.fn, 'network');
  } finally {
    http.close(force: true);
  }
}

Future<Reply> _exchange(HttpClient http, Client c, String path) async {
  final request = await http.getUrl(Uri.parse('${c.baseUrl}$path'));
  request.followRedirects = false;
  request.headers
    ..set(HttpHeaders.acceptHeader, 'application/json')
    ..set(HttpHeaders.userAgentHeader, c.userAgent);
  final response = await request.close();
  if (response.statusCode == 429) {
    final header =
        response.headers[HttpHeaders.retryAfterHeader]?.join(', ') ?? '';
    throw BrasilInterfaceApiException(
      ErrorKind.rateLimited,
      c.fn,
      '${c.fn}: HTTP 429',
      retryAfter: _retryAfterOf(header),
    );
  }
  final text = await response
      .transform(const Utf8Decoder(allowMalformed: true))
      .join();
  return Reply(status: response.statusCode, text: text);
}

/// GET with the C-NET-3 retries. Gives a 2xx or 404 reply, and raises for
/// anything else.
Future<Reply> get(Client c, String path) async {
  var attempt = 0;
  while (true) {
    BrasilInterfaceApiException failure;
    try {
      final reply = await _request(c, path);
      if ((reply.status >= 200 && reply.status < 300) || reply.status == 404) {
        return reply;
      }
      failure = _error(ErrorKind.upstream, c.fn, 'HTTP ${reply.status}');
      if (!_retryStatus.contains(reply.status)) throw failure;
    } on BrasilInterfaceApiException catch (e) {
      if (e.kind != ErrorKind.network && e.kind != ErrorKind.timeout) rethrow;
      failure = e;
    }
    if (attempt == _waits.length) throw failure;
    await Future<void>.delayed(_waits[attempt]);
    attempt++;
  }
}

/// The JSON of a reply body, or null when it is not JSON.
Object? jsonOf(String text) {
  try {
    return jsonDecode(text);
  } on FormatException {
    return null;
  }
}

/// The JSON of a 2xx reply. A 404 raises `not_found`.
Future<Object?> getJson(Client c, String path) async {
  final reply = await get(c, path);
  if (reply.status == 404) {
    throw _error(ErrorKind.notFound, c.fn, 'HTTP 404');
  }
  return jsonOf(reply.text);
}
