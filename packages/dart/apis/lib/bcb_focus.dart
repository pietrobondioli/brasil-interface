/// BCB Focus: the annual market expectations of one indicator, read through the
/// Olinda service (bcbFocus.R1 to R8). Network: the default host is
/// `olinda.bcb.gov.br`.
///
/// Import with a prefix:
/// `import 'package:brasil_interface_apis/bcb_focus.dart' as bcb_focus;`
library;

import 'dart:convert';

import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/http.dart';
import 'package:brasil_interface_apis/src/iso_date.dart';
import 'package:brasil_interface_apis/src/reply.dart';
import 'package:brasil_interface_apis/src/text.dart';

export 'package:brasil_interface_apis/src/errors.dart'
    show BrasilInterfaceApiException, ErrorKind;

/// One annual row of a Focus survey. The decimals are strings, as the BCB
/// writes them. [detail], [min], [max] and [respondents] are null when the
/// reply sends null (bcbFocus.R3).
final class Expectation {
  /// Creates a row.
  const new({
    required this.indicator,
    required this.detail,
    required this.surveyDate,
    required this.referenceYear,
    required this.mean,
    required this.median,
    required this.standardDeviation,
    required this.min,
    required this.max,
    required this.respondents,
    required this.baseCount,
  });

  /// The indicator, as the reply names it.
  final String indicator;

  /// The detail of the indicator, or null.
  final String? detail;

  /// The ISO date of the survey.
  final String surveyDate;

  /// The year the expectation is for.
  final String referenceYear;

  /// The mean, a decimal string.
  final String mean;

  /// The median, a decimal string.
  final String median;

  /// The standard deviation, a decimal string.
  final String standardDeviation;

  /// The lowest expectation, a decimal string, or null.
  final String? min;

  /// The highest expectation, a decimal string, or null.
  final String? max;

  /// The number of respondents, or null.
  final int? respondents;

  /// The size of the calculation base.
  final int baseCount;

  @override
  String toString() =>
      'Expectation(indicator: $indicator, surveyDate: $surveyDate, '
      'referenceYear: $referenceYear, mean: $mean)';
}

const String _baseUrl = 'https://olinda.bcb.gov.br';
const String _path =
    '/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais';
// RFC 3986 unreserved characters, as an OData literal keeps them (bcbFocus.R2).
const String _unreserved =
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~';

/// The indicator after the C-NORM-2 trim (bcbFocus.R1): at most 256 code
/// points, well-formed, and not empty.
String _indicatorOf(String fn, String value) {
  final text = trim(
    underCap(
      fn,
      'indicator',
      value,
      rule: 'bcbFocus.R1',
      kind: ErrorKind.invalidInput,
    ),
  );
  if (text.isEmpty) {
    throw badArgument(fn, 'indicator', 'bcbFocus.R1', 'indicator is empty');
  }
  return text;
}

/// The OData string literal of [text] (bcbFocus.R2): each quote doubled, then
/// the UTF-8 bytes that are not unreserved written as `%XX`.
String _literalOf(String text) {
  final out = StringBuffer();
  for (final b in utf8.encode(text.replaceAll("'", "''"))) {
    final c = String.fromCharCode(b);
    if (b < 0x80 && _unreserved.contains(c)) {
      out.write(c);
    } else {
      out.write('%${b.toRadixString(16).toUpperCase().padLeft(2, '0')}');
    }
  }
  return out.toString();
}

/// One row of the reply (bcbFocus.R3). A missing field, or one of the wrong
/// type, is `upstream`.
Expectation _expectationOf(String fn, Object? raw) {
  final row = Item(fn, raw);
  final surveyDate = row.text('Data');
  if (parseDay(surveyDate) == null) throw mismatch(fn);
  return Expectation(
    indicator: row.text('Indicador'),
    detail: row.textOrNull('IndicadorDetalhe'),
    surveyDate: surveyDate,
    referenceYear: row.text('DataReferencia'),
    mean: row.decimal('Media'),
    median: row.decimal('Mediana'),
    standardDeviation: row.decimal('DesvioPadrao'),
    min: row.decimalOrNull('Minimo'),
    max: row.decimalOrNull('Maximo'),
    respondents: row.wholeOrNull('numeroRespondentes'),
    baseCount: row.whole('baseCalculo'),
  );
}

/// Every annual row of [indicator], newest survey first (bcbFocus.R4). An
/// indicator with no rows, or one the service does not know, gives an empty
/// list (R5). Throws `invalid_input` for text that is not an indicator, and
/// `invalid_argument` for an empty one, before any request.
Future<List<Expectation>> getExpectations(
  String indicator, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'bcbFocus.getExpectations';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final literal = _literalOf(_indicatorOf(fn, indicator));
  final path =
      '$_path?\$filter=Indicador%20eq%20%27$literal%27'
      r'&$orderby=Data%20desc,DataReferencia%20desc&$format=json';
  final body = await getJson(
    client,
    path,
    keepNumbers: true,
    notFoundRule: 'bcbFocus.R6',
  );
  return [
    for (final raw in Item(fn, body).array('value')) _expectationOf(fn, raw),
  ];
}
