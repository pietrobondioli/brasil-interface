import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';
import 'dart:typed_data';

import 'package:brasil_interface_apis/src/errors.dart';

/// The version in the default `User-Agent` (C-NET-2).
const String version = '0.1.0';

/// The longest timeout the timer takes: the same clamp as the TypeScript
/// package (32-bit milliseconds).
const Duration _longest = Duration(milliseconds: 2147483647);

/// Waits before the first and the second retry (C-NET-3).
const List<Duration> _waits = [Duration(seconds: 1), Duration(seconds: 2)];
// Printable ASCII without `?`, `#` and `\`: the path is added at the end
// (C-NET-2).
final RegExp _urlText = RegExp(r'^[!"$->@-\[\]-~]+$');
// A port: 1 to 5 digits with no leading zero (DEC-350). Its value is checked
// against 65535 where it is read.
final RegExp _portText = RegExp(r'^[1-9][0-9]{0,4}$');
// A dot segment, written with `.` or with `%2e` for each dot (DEC-348).
final RegExp _dotSegment = RegExp(r'^(?:\.|%2[eE]){1,2}$');
// Not only spaces, and no line break, which would start another header.
final RegExp _agentText = RegExp(r'^ *[!-~][ -~]*$');
const List<String> _schemes = ['http', 'https'];
const List<int> _retryStatus = [502, 503, 504];
// Digits only. A count above the cap gives no wait (DEC-343).
final RegExp _seconds = RegExp(r'^[0-9]+$');
const int _maxWait = 2147483647; // seconds: the cap of DEC-343
// Bytes the HTTP library hands over, after any gzip it undoes itself (DEC-340).
const int _maxBody = 33554432;
const List<String> _months = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', //
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', //
];

const _shortDay = 'Mon|Tue|Wed|Thu|Fri|Sat|Sun';
const _longDay = 'Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday';

/// The three forms of an HTTP date (RFC 9110, section 5.6.7). The weekday is
/// one of the seven names (DEC-344).
final List<RegExp> _httpDates = [
  RegExp(
    '^(?:$_shortDay), (?<day>[0-9]{2}) (?<month>[A-Z][a-z]{2}) '
    r'(?<year>[0-9]{4}) (?<time>[0-9]{2}:[0-9]{2}:[0-9]{2}) GMT$',
  ),
  RegExp(
    '^(?:$_longDay), (?<day>[0-9]{2})-(?<month>[A-Z][a-z]{2})'
    r'-(?<year>[0-9]{2}) (?<time>[0-9]{2}:[0-9]{2}:[0-9]{2}) GMT$',
  ),
  RegExp(
    '^(?:$_shortDay) (?<month>[A-Z][a-z]{2}) (?<day>[ 0-9][0-9]) '
    r'(?<time>[0-9]{2}:[0-9]{2}:[0-9]{2}) (?<year>[0-9]{4})$',
  ),
];

/// Where and how one call sends its requests. [fn] is the spec id its errors
/// carry.
final class Client {
  /// Creates the client of one call.
  const new({
    required this.fn,
    required this.baseUrl,
    required this.timeout,
    required this.userAgent,
    required this.numberKey,
  });

  /// The spec id of the function.
  final String fn;

  /// The root of the API, without a final `/`.
  final String baseUrl;

  /// The time for each try, body included.
  final Duration timeout;

  /// The `User-Agent` header.
  final String userAgent;

  /// The key that marks a number as text in this call (brasilApi.R18).
  final String numberKey;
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
    throw badArgument(fn, 'timeout', 'C-NET-2', 'timeout must be above 0');
  }
  final url = baseUrl ?? defaultUrl;
  final root = Uri.tryParse(url);
  if (root == null ||
      !_urlText.hasMatch(url) ||
      !_schemes.contains(root.scheme) ||
      root.host.isEmpty ||
      _refusedAuthority(url)) {
    throw badArgument(
      fn,
      'baseUrl',
      'C-NET-2',
      'baseUrl must be an absolute http or https URL',
    );
  }
  final agent = userAgent ?? 'brasil-interface/$version';
  if (!_agentText.hasMatch(agent)) {
    throw badArgument(
      fn,
      'userAgent',
      'C-NET-2',
      'userAgent must be printable ASCII',
    );
  }
  return Client(
    fn: fn,
    baseUrl: url.endsWith('/') ? url.substring(0, url.length - 1) : url,
    timeout: timeout > _longest ? _longest : timeout,
    userAgent: agent,
    numberKey: _numberKey(),
  );
}

/// A key drawn from a secure source for one call. A reply cannot know it, so
/// only a number this call wrapped is read as text (brasilApi.R18).
String _numberKey() {
  final random = Random.secure();
  return [
    for (var i = 0; i < 16; i++)
      random.nextInt(256).toRadixString(16).padLeft(2, '0'),
  ].join();
}

/// Whether [url] has user info, a `%` in its authority, a port the spec does
/// not allow, or a dot segment in its path (C-NET-2, DEC-348, DEC-350). Called
/// once the scheme and host are known, so the URL has its `//`.
bool _refusedAuthority(String url) {
  final parts = url.substring(url.indexOf('//') + 2).split('/');
  final authority = parts.first;
  if (authority.contains('@') || authority.contains('%')) return true;
  if (parts.skip(1).any(_dotSegment.hasMatch)) return true;
  // The port follows the last colon, unless that colon is inside `[...]`.
  final colon = authority.lastIndexOf(':');
  if (colon < 0 || colon < authority.lastIndexOf(']')) return false;
  final port = authority.substring(colon + 1);
  return !_portText.hasMatch(port) || int.parse(port) > 65535;
}

/// The wait a `Retry-After` header asks for (C-NET-3): seconds, or an HTTP date
/// that gives zero when it is in the past. Null for text in neither form, or
/// for a date that does not exist.
Duration? retryAfterOf(String header, {DateTime? now}) {
  final text = header.replaceAll(RegExp(r'^[ \t]+|[ \t]+$'), '');
  if (_seconds.hasMatch(text)) {
    final count = BigInt.parse(text); // BigInt: a long count does not overflow
    return count > BigInt.from(_maxWait)
        ? null
        : Duration(seconds: count.toInt());
  }
  final current = now ?? DateTime.now();
  for (final form in _httpDates) {
    final match = form.firstMatch(text);
    if (match == null) continue;
    final at = _instantOf(match, current.toUtc().year);
    if (at == null) return null;
    // Whole seconds, rounded up (C-NET-3).
    final seconds = (at.difference(current).inMilliseconds / 1000).ceil();
    if (seconds > _maxWait) return null;
    return Duration(seconds: seconds < 0 ? 0 : seconds);
  }
  return null;
}

/// The UTC time of an HTTP date [match], or null when its day, month or time of
/// day does not exist, or its year is 0000 (C-NET-3). A two-digit year is in
/// this century, or in the last one when that would be more than 50 years
/// ahead (C-NET-3).
DateTime? _instantOf(RegExpMatch match, int thisYear) {
  final yearText = match.namedGroup('year')!;
  var year = int.parse(yearText);
  if (yearText.length == 2) {
    final near = thisYear - thisYear % 100 + year;
    year = near > thisYear + 50 ? near - 100 : near;
  }
  final month = _months.indexOf(match.namedGroup('month')!) + 1;
  final day = int.parse(match.namedGroup('day')!.trim());
  final clock = match.namedGroup('time')!.split(':').map(int.parse).toList();
  final hour = clock[0];
  final minute = clock[1];
  final second = clock[2];
  if (year == 0 || month == 0 || hour > 23 || minute > 59 || second > 59) {
    return null;
  }
  final at = DateTime.utc(year, month, day, hour, minute, second);
  // DateTime rolls 31 February over to March, so the date must come back
  // as it went in.
  return at.month == month && at.day == day ? at : null;
}

BrasilInterfaceApiException _error(
  ErrorKind kind,
  String fn,
  String rule,
  String message,
) {
  return BrasilInterfaceApiException(kind, fn, '$fn: $message', rule: rule);
}

/// A reply body outside the shape the rules give (R12).
BrasilInterfaceApiException mismatch(String fn) {
  return _error(
    ErrorKind.upstream,
    fn,
    'C-ERR-2',
    'the reply has an unknown shape',
  );
}

/// A 400 the service sends for the value: the field and the rule it refuses
/// (brasilApi.R2).
typedef Refusal = ({String field, String rule});

/// One request, with no retry. A 429 raises here; any other status comes back.
/// The exchange runs in a guarded zone: bytes the server sends after a reply
/// make the HTTP client fail outside this call, and that error must not end
/// the process (DEC-340). The zone error waits one event turn, so a reply that
/// came in the same packet is delivered first. The first outcome wins.
Future<Reply> _request(Client c, String path) {
  final http = HttpClient();
  final done = Completer<Reply>();
  void abort(Object error) {
    if (!done.isCompleted) done.completeError(_failureOf(c, error));
  }

  unawaited(
    runZonedGuarded(
      () => _exchange(
        http,
        c,
        path,
      ).timeout(c.timeout).then<void>(done.complete, onError: abort),
      (error, _) => Timer.run(() => abort(error)),
    ),
  );
  return done.future.whenComplete(() => http.close(force: true));
}

BrasilInterfaceApiException _failureOf(Client c, Object error) {
  if (error is BrasilInterfaceApiException) return error;
  if (error is TimeoutException) {
    return _error(ErrorKind.timeout, c.fn, 'C-ERR-2', 'timeout');
  }
  return _error(ErrorKind.network, c.fn, 'C-ERR-2', 'network');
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
      rule: 'C-ERR-2',
      retryAfter: retryAfterOf(header),
    );
  }
  final status = response.statusCode;
  // Only a 2xx or 404 body is read (DEC-340), and it must be UTF-8 (DEC-341).
  if (!((status >= 200 && status < 300) || status == 404)) {
    return Reply(status: status, text: '');
  }
  final bytes = BytesBuilder(copy: false);
  await for (final chunk in response) {
    bytes.add(chunk);
    if (bytes.length > _maxBody) {
      throw _error(
        ErrorKind.upstream,
        c.fn,
        'C-ERR-2',
        'the body is over 32 MiB',
      );
    }
  }
  final raw = bytes.takeBytes();
  // utf8.decode drops a leading byte order mark. DEC-341 keeps it as U+FEFF,
  // so the body is not JSON and is upstream.
  final bom =
      raw.length >= 3 && raw[0] == 0xef && raw[1] == 0xbb && raw[2] == 0xbf;
  final String text;
  try {
    text = (bom ? '\uFEFF' : '') + utf8.decode(raw);
  } on FormatException {
    throw _error(ErrorKind.upstream, c.fn, 'C-ERR-2', 'the body is not UTF-8');
  }
  return Reply(status: status, text: text);
}

/// GET with the C-NET-3 retries. Gives a 2xx or 404 reply, and raises for
/// anything else. A 400 with a [refusal] is `invalid_input` for its field.
Future<Reply> get(Client c, String path, {Refusal? refusal}) async {
  var attempt = 0;
  while (true) {
    BrasilInterfaceApiException failure;
    try {
      final reply = await _request(c, path);
      if ((reply.status >= 200 && reply.status < 300) || reply.status == 404) {
        return reply;
      }
      failure = reply.status == 400 && refusal != null
          ? BrasilInterfaceApiException(
              ErrorKind.invalidInput,
              c.fn,
              '${c.fn}: refused by the service',
              rule: refusal.rule,
              field: refusal.field,
            )
          : _error(ErrorKind.upstream, c.fn, 'C-ERR-2', 'HTTP ${reply.status}');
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

// A string, or a JSON number. A string is matched first, so a number inside one
// is not a token. The closing quote is optional: an unclosed string then takes
// the rest of the text, so matching never restarts inside it.
// The string is unrolled: an alternation per character overflows the stack on
// a long string (a 100 KB one does).
final RegExp _jsonToken = RegExp(
  r'"[^"\\]*(?:\\.[^"\\]*)*"?|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?',
);

/// The body with each JSON number written as `{"<key>": "<its text>"}`, so
/// jsonDecode keeps the digits of `0.0000001` and of `1e-3` (brasilApi.R18).
/// [key] is the call's own key, so a reply cannot send a number.
String numbersAsText(String text, String key) =>
    text.replaceAllMapped(_jsonToken, (m) {
      final token = m[0]!;
      return token.startsWith('"') ? token : '{"$key":"$token"}';
    });

/// The JSON of a reply body, or null when it is not JSON. With [numberKey]
/// each number is read as its text.
Object? jsonOf(String text, {String? numberKey}) {
  try {
    return jsonDecode(
      numberKey == null ? text : numbersAsText(text, numberKey),
    );
  } on FormatException {
    return null;
  }
}

/// The JSON of a 2xx reply. A 404 raises `not_found` under [notFoundRule].
/// [keepNumbers] reads each number as its text.
Future<Object?> getJson(
  Client c,
  String path, {
  Refusal? refusal,
  bool keepNumbers = false,
  String notFoundRule = 'C-ERR-2',
}) async {
  final reply = await get(c, path, refusal: refusal);
  if (reply.status == 404) {
    throw _error(ErrorKind.notFound, c.fn, notFoundRule, 'HTTP 404');
  }
  return jsonOf(reply.text, numberKey: keepNumbers ? c.numberKey : null);
}
