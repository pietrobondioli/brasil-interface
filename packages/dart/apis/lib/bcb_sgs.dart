/// BCB SGS: a value series of the Central Bank's time series system, between
/// two ISO dates. Network: the default host is `api.bcb.gov.br`.
///
/// Import with a prefix:
/// `import 'package:brasil_interface_apis/bcb_sgs.dart' as bcb_sgs;`
library;

import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/http.dart';
import 'package:brasil_interface_apis/src/iso_date.dart';

export 'package:brasil_interface_apis/src/errors.dart'
    show BrasilInterfaceApiException, ErrorKind;

/// One point of a series: an ISO date and the value as the API wrote it.
final class SeriesPoint {
  /// Creates one point.
  const new({required this.date, required this.value});

  /// The ISO date of the point.
  final String date;

  /// The value, a decimal string. No float, no rounding (bcbSgs.R5).
  final String value;

  @override
  String toString() => 'SeriesPoint(date: $date, value: $value)';
}

const String _baseUrl = 'https://api.bcb.gov.br';
const int _maxSafe = 9007199254740991; // R1: 2^53 - 1
final RegExp _replyDate = RegExp(r'^([0-9]{2})/([0-9]{2})/([0-9]{4})$');
final RegExp _decimal = RegExp(r'^-?[0-9]+(?:\.[0-9]+)?$');

/// The day of [value], or `invalid_input` naming [field] (bcbSgs.R2).
int _dayOf(String fn, String field, String value) {
  final day = parseDay(value);
  if (day == null) {
    throw BrasilInterfaceApiException(
      ErrorKind.invalidInput,
      fn,
      '$fn: not an ISO date: $value',
      rule: 'bcbSgs.R2',
      field: field,
    );
  }
  return day;
}

/// Consecutive windows of at most ten years, in date order (bcbSgs.R3).
List<(int, int)> _windows(int start, int end) {
  final out = <(int, int)>[];
  var from = start;
  while (true) {
    final last = tenYearsLater(from) - 1;
    if (last >= end) {
      out.add((from, end));
      return out;
    }
    out.add((from, last));
    from = last + 1;
  }
}

/// One object of a reply (bcbSgs.R5). Anything else is `upstream`.
SeriesPoint _pointOf(String fn, Object? item) {
  final fields = item is Map<String, Object?>
      ? item
      : const <String, Object?>{};
  final data = fields['data'];
  final valor = fields['valor'];
  final match = data is String ? _replyDate.firstMatch(data) : null;
  if (match == null) throw mismatch(fn);
  final date = '${match[3]}-${match[2]}-${match[1]}';
  if (parseDay(date) == null || valor is! String || !_decimal.hasMatch(valor)) {
    throw mismatch(fn);
  }
  return SeriesPoint(date: date, value: valor);
}

/// The points of one window. A 404 with an `erro` object means there are none
/// (bcbSgs.R6). Any other 404 is `not_found` (R7).
Future<List<SeriesPoint>> _windowPoints(Client client, String path) async {
  final fn = client.fn;
  final reply = await get(client, path);
  final body = jsonOf(reply.text);
  if (reply.status == 404) {
    final erro = body is Map<String, Object?> ? body['erro'] : null;
    if (erro is Map<String, Object?> || erro is List<Object?>) return [];
    throw BrasilInterfaceApiException(
      ErrorKind.notFound,
      fn,
      '$fn: HTTP 404',
      rule: 'bcbSgs.R7',
    );
  }
  if (body is! List<Object?>) throw mismatch(fn);
  return [for (final item in body) _pointOf(fn, item)];
}

/// The points of a series from [startDate] to [endDate], both included, in
/// date order. Throws `invalid_argument` for a bad code, or for a start after
/// the end, and `invalid_input` for a date that does not exist. Every check
/// comes before the first request.
Future<List<SeriesPoint>> getSeries(
  int code,
  String startDate,
  String endDate, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) => _series(
  'bcbSgs.getSeries',
  code,
  startDate,
  endDate,
  baseUrl: baseUrl,
  timeout: timeout,
  userAgent: userAgent,
);

/// The daily Selic rate (% a.d.) from [startDate] to [endDate], both included,
/// in date order (bcbSgs.R11): series 11, with the rules and errors of
/// [getSeries], except that its errors name `bcbSgs.selic`.
Future<List<SeriesPoint>> selic(
  String startDate,
  String endDate, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) => _series(
  'bcbSgs.selic',
  11,
  startDate,
  endDate,
  baseUrl: baseUrl,
  timeout: timeout,
  userAgent: userAgent,
);

/// The monthly IPCA change (% a month) from [startDate] to [endDate], both
/// included, in date order (bcbSgs.R12): series 433, with the rules and errors
/// of [getSeries], except that its errors name `bcbSgs.ipca`.
Future<List<SeriesPoint>> ipca(
  String startDate,
  String endDate, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) => _series(
  'bcbSgs.ipca',
  433,
  startDate,
  endDate,
  baseUrl: baseUrl,
  timeout: timeout,
  userAgent: userAgent,
);

/// The daily CDI rate (% a.d.) from [startDate] to [endDate], both included, in
/// date order (bcbSgs.R13): series 12, with the rules and errors of
/// [getSeries], except that its errors name `bcbSgs.cdi`.
Future<List<SeriesPoint>> cdi(
  String startDate,
  String endDate, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) => _series(
  'bcbSgs.cdi',
  12,
  startDate,
  endDate,
  baseUrl: baseUrl,
  timeout: timeout,
  userAgent: userAgent,
);

/// The points of a series, with the errors named after [fn] (getSeries, selic,
/// ipca or cdi).
Future<List<SeriesPoint>> _series(
  String fn,
  int code,
  String startDate,
  String endDate, {
  required String? baseUrl,
  required Duration timeout,
  required String? userAgent,
}) async {
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  if (code < 1 || code > _maxSafe) {
    throw badArgument(fn, 'code', 'bcbSgs.R1', 'code must be 1 or more');
  }
  final start = _dayOf(fn, 'startDate', startDate);
  final end = _dayOf(fn, 'endDate', endDate);
  if (start > end) {
    throw badArgument(
      fn,
      'startDate',
      'bcbSgs.R2',
      'startDate is after endDate',
    );
  }
  final points = <SeriesPoint>[];
  for (final (from, to) in _windows(start, end)) {
    final range = 'dataInicial=${brazilian(from)}&dataFinal=${brazilian(to)}';
    final path = '/dados/serie/bcdata.sgs.$code/dados?formato=json&$range';
    points.addAll(await _windowPoints(client, path));
  }
  points.sort((a, b) => a.date.compareTo(b.date));
  return points;
}
