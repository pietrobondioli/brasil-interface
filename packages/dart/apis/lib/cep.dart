/// CEP: the address of a postal code, from ViaCEP or BrasilAPI, and the
/// addresses that a UF, city and street search finds on ViaCEP. Network: the
/// default hosts are `viacep.com.br` and `brasilapi.com.br`. No key.
///
/// Import with a prefix:
/// `import 'package:brasil_interface_apis/cep.dart' as cep;`
library;

import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/http.dart';
import 'package:brasil_interface_apis/src/reply.dart';
import 'package:brasil_interface_apis/src/text.dart';

export 'package:brasil_interface_apis/src/errors.dart'
    show BrasilInterfaceApiException, ErrorKind;

/// The provider of [getAddressInfo] (cep.R23).
enum Provider {
  /// ViaCEP, the default.
  viaCep,

  /// BrasilAPI.
  brasilApi,
}

/// A Brazilian address by CEP: only the fields both providers give (cep.R24).
final class CepAddress {
  /// Creates an address.
  const new({
    required this.cep,
    required this.uf,
    required this.city,
    required this.neighborhood,
    required this.street,
  });

  /// The CEP, eight digits, without the hyphen.
  final String cep;

  /// The UF (sigla), for example `SP`.
  final String uf;

  /// The city.
  final String city;

  /// The neighbourhood, empty when the provider has none.
  final String neighborhood;

  /// The street, empty when the provider has none.
  final String street;
}

const String _viaCepUrl = 'https://viacep.com.br';
const String _brasilApiUrl = 'https://brasilapi.com.br';
final RegExp _separators = RegExp(r'[.\- ]');
final RegExp _symbol = RegExp('[^0-9A-Za-z]');
final RegExp _letter = RegExp('[A-Za-z]');
final RegExp _eight = RegExp(r'^[0-9]{8}$');

/// The CEP once trimmed and without its separators, or `invalid_input` (cep.R1
/// to R3).
String _cepOf(String fn, String value) {
  final key = trim(
    underCap(fn, 'cep', value, rule: 'cep.R1', kind: ErrorKind.invalidInput),
  ).replaceAll(_separators, '');
  if (_eight.hasMatch(key)) return key;
  final rule = key.contains(_symbol)
      ? 'cep.R2'
      : key.contains(_letter)
      ? 'cep.R3'
      : 'cep.R1';
  throw badInput(fn, 'cep', rule, 'cep is not 8 digits');
}

/// Eight digits from a provider reply, or `upstream` (cep.R25).
String _digitsOf(String fn, String value) {
  if (!_eight.hasMatch(value)) throw mismatch(fn);
  return value;
}

/// A search term once trimmed, or `invalid_input` when it has fewer than three
/// characters (cep.R13).
String _termOf(String fn, String field, String value) {
  if (!wellFormed(value)) {
    throw badInput(fn, field, 'C-NORM-1', '$field is not valid text');
  }
  final term = trim(value);
  if (term.runes.length < 3) {
    throw badInput(fn, field, 'cep.R13', '$field has fewer than 3 characters');
  }
  return term;
}

/// cep.R25: the ViaCEP fields, with the first hyphen taken out of `cep`.
CepAddress _viaCepOf(String fn, Item raw) => CepAddress(
  cep: _digitsOf(fn, raw.text('cep').replaceFirst('-', '')),
  uf: raw.text('uf'),
  city: raw.text('localidade'),
  neighborhood: raw.text('bairro'),
  street: raw.text('logradouro'),
);

/// cep.R25: the BrasilAPI fields.
CepAddress _brasilApiOf(String fn, Item raw) => CepAddress(
  cep: _digitsOf(fn, raw.text('cep')),
  uf: raw.text('state'),
  city: raw.text('city'),
  neighborhood: raw.text('neighborhood'),
  street: raw.text('street'),
);

/// cep.R26: ViaCEP answers 200 with `erro` set when it does not have the CEP.
/// The text `"true"` and the boolean `true` both count.
bool _isNotFound(Object? body) =>
    body is Map<String, Object?> &&
    (body['erro'] == 'true' || body['erro'] == true);

/// The address of [cep], or null when the provider does not have it
/// (cep.R11, R26, R27). The default provider is ViaCEP (cep.R23). A value that
/// is not 8 digits is `invalid_input`, before any request (cep.R9).
Future<CepAddress?> getAddressInfo(
  String cep, {
  Provider provider = Provider.viaCep,
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'cep.getAddressInfo';
  final client = clientOf(
    fn,
    provider == Provider.viaCep ? _viaCepUrl : _brasilApiUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final key = _cepOf(fn, cep);
  if (provider == Provider.brasilApi) {
    return await recordOr404(
      client,
      '/api/cep/v2/$key',
      (raw) => _brasilApiOf(fn, raw),
    );
  }
  final body = await getJson(client, '/ws/$key/json/');
  return _isNotFound(body) ? null : _viaCepOf(fn, Item(fn, body));
}

/// The addresses that a ViaCEP search by [uf], [city] and [street] finds, in
/// the order of the reply (cep.R14, R28). A city or street of fewer than three
/// characters is `invalid_input`; a bad UF is `invalid_argument`.
Future<List<CepAddress>> getInfoByAddress(
  String uf,
  String city,
  String street, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'cep.getInfoByAddress';
  final client = clientOf(
    fn,
    _viaCepUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final state = ufOf(fn, uf);
  final town = _termOf(fn, 'city', city);
  final road = _termOf(fn, 'street', street);
  final body = await getJson(
    client,
    '/ws/$state/${Uri.encodeComponent(town)}/${Uri.encodeComponent(road)}/json/',
  );
  return listOf(fn, body, (raw) => _viaCepOf(fn, raw));
}
