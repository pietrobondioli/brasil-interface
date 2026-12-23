/// BCB PTAX: the closing rate of a currency on one day, read through the
/// Olinda service (bcbPtax.R1 to R8). Network: the default host is
/// `olinda.bcb.gov.br`.
///
/// Import with a prefix:
/// `import 'package:brasil_interface_apis/bcb_ptax.dart' as bcb_ptax;`
library;

import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/http.dart';
import 'package:brasil_interface_apis/src/iso_date.dart';
import 'package:brasil_interface_apis/src/reply.dart';
import 'package:brasil_interface_apis/src/text.dart';

export 'package:brasil_interface_apis/src/errors.dart'
    show BrasilInterfaceApiException, ErrorKind;

/// The closing PTAX rate of one currency on one day. [buy] and [sell] are
/// decimal strings, as the BCB writes them (bcbPtax.R4).
final class PtaxRate {
  /// Creates a rate.
  const new({
    required this.date,
    required this.currency,
    required this.buy,
    required this.sell,
  });

  /// The ISO date asked for.
  final String date;

  /// The currency code, trimmed and in upper case.
  final String currency;

  /// The buy rate (`cotacaoCompra`).
  final String buy;

  /// The sell rate (`cotacaoVenda`).
  final String sell;

  @override
  String toString() =>
      'PtaxRate(date: $date, currency: $currency, buy: $buy, sell: $sell)';
}

const String _baseUrl = 'https://olinda.bcb.gov.br';
const String _closing = 'Fechamento PTAX'; // R4: the closing bulletin
final RegExp _threeLetters = RegExp(r'^[A-Za-z]{3}$');

/// The currency code of [value] (bcbPtax.R1): at most 256 code points and
/// well-formed text, trimmed, then three ASCII letters in upper case.
String _currencyOf(String fn, String value) {
  final code = trim(
    underCap(
      fn,
      'currency',
      value,
      rule: 'bcbPtax.R1',
      kind: ErrorKind.invalidInput,
    ),
  );
  if (!_threeLetters.hasMatch(code)) {
    throw badArgument(
      fn,
      'currency',
      'bcbPtax.R1',
      'currency must be three letters',
    );
  }
  return code.toUpperCase();
}

/// The latest closing bulletin of a reply (bcbPtax.R4), or null when it has
/// none (R5). Every row's bulletin and time are read, so a row without them is
/// `upstream`.
Item? _closingOf(String fn, Object? body) {
  Item? best;
  var bestTime = '';
  for (final raw in Item(fn, body).array('value')) {
    final row = Item(fn, raw);
    final bulletin = row.text('tipoBoletim');
    final time = row.text('dataHoraCotacao');
    if (bulletin == _closing &&
        (best == null || time.compareTo(bestTime) > 0)) {
      best = row;
      bestTime = time;
    }
  }
  return best;
}

/// The closing PTAX rate of [currency] on [date] (an ISO date), or null when
/// there is none (bcbPtax.R5): weekends, holidays, future dates and codes the
/// BCB does not publish. Checks run in this order, before any request: the
/// options, the currency, then the date.
Future<PtaxRate?> getRate(
  String currency,
  String date, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'bcbPtax.getRate';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final code = _currencyOf(fn, currency);
  final day = parseDay(date);
  if (day == null) {
    throw badInput(fn, 'date', 'bcbPtax.R2', 'date is not an ISO date');
  }
  final iso = isoDate(day);
  final monthFirst =
      '${iso.substring(5, 7)}-${iso.substring(8)}-${iso.substring(0, 4)}';
  final path =
      '/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)'
      "?@moeda='$code'&@dataCotacao='$monthFirst'&\$format=json";
  final body = await getJson(
    client,
    path,
    keepNumbers: true,
    notFoundRule: 'bcbPtax.R6',
  );
  final row = _closingOf(fn, body);
  if (row == null) return null;
  return PtaxRate(
    date: iso,
    currency: code,
    buy: row.decimal('cotacaoCompra'),
    sell: row.decimal('cotacaoVenda'),
  );
}
