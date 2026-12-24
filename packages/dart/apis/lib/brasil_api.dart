/// BrasilAPI: a community API that gathers Brazilian public data. Eleven
/// functions: CNPJ, banks, DDD, holidays, FIPE brands, ISBN, NCM, Pix
/// participants, `.br` availability, reference rates and the CPTEC forecast.
/// Network: the default host is `brasilapi.com.br`. No key.
///
/// Import with a prefix:
/// `import 'package:brasil_interface_apis/brasil_api.dart' as brasil_api;`
library;

import 'package:brasil_interface_apis/src/brasil_api_types.dart';
import 'package:brasil_interface_apis/src/errors.dart';
import 'package:brasil_interface_apis/src/http.dart';
import 'package:brasil_interface_apis/src/reply.dart';
import 'package:brasil_interface_apis/src/text.dart';

export 'package:brasil_interface_apis/src/brasil_api_types.dart';
export 'package:brasil_interface_apis/src/errors.dart'
    show BrasilInterfaceApiException, ErrorKind;

const String _baseUrl = 'https://brasilapi.com.br';
const int _maxSafe = 9007199254740991;
const int _domainLongest = 253;
const int _yearFirst = 1900;
const int _yearLast = 2199;
final RegExp _cnpjSeparators = RegExp('[./ -]');
final RegExp _isbnSeparators = RegExp('[ -]');
final RegExp _fourteen = RegExp(r'^[0-9]{14}$');
final RegExp _eight = RegExp(r'^[0-9]{8}$');
final RegExp _two = RegExp(r'^[0-9]{2}$');
final RegExp _isbn = RegExp(
  r'^(?:[0-9]{9}[0-9X]|[0-9]{13})$',
  caseSensitive: false,
);
final RegExp _upper = RegExp('[A-Z]');
final RegExp _domain = RegExp(r'^(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+br$');

/// [key] when it has the [form] the rule gives, or `invalid_argument` naming
/// [field].
String _formOf(String fn, String field, String rule, String key, RegExp form) {
  if (!form.hasMatch(key)) {
    throw badArgument(fn, field, rule, '$field has the wrong form');
  }
  return key;
}

CnpjInfo _cnpjOf(Item raw) => CnpjInfo(
  cnpj: raw.text('cnpj'),
  legalName: raw.text('razao_social'),
  tradeName: raw.text('nome_fantasia'),
  status: raw.text('descricao_situacao_cadastral'),
  openedOn: raw.optText('data_inicio_atividade'),
  city: raw.text('municipio'),
  uf: raw.text('uf'),
  zipCode: raw.digits('cep', 8),
);

Bank _bankOf(Item raw) => Bank(
  ispb: raw.text('ispb'),
  name: raw.text('name'),
  code: raw.optInt('code'),
  fullName: raw.text('fullName'),
);

Holiday _holidayOf(Item raw) => Holiday(
  date: raw.text('date'),
  name: raw.text('name'),
  category: raw.text('type'),
);

FipeBrand _brandOf(Item raw) =>
    FipeBrand(code: raw.text('valor'), name: raw.text('nome'));

IsbnBook _isbnOf(Item raw) => IsbnBook(
  isbn: raw.digits('isbn', 13),
  title: raw.text('title'),
  subtitle: raw.optText('subtitle'),
  authors: raw.texts('authors'),
  publisher: raw.optText('publisher'),
  year: raw.optInt('year'),
);

NcmCode _ncmOf(Item raw) => NcmCode(
  code: raw.digits('codigo', 8, drop: '.'),
  description: raw.text('descricao'),
  startDate: raw.text('data_inicio'),
  endDate: raw.text('data_fim'),
);

PixParticipant _participantOf(Item raw) => PixParticipant(
  ispb: raw.text('ispb'),
  name: raw.text('nome'),
  shortName: raw.text('nome_reduzido'),
  modality: raw.text('modalidade_participacao'),
  participationType: raw.text('tipo_participacao'),
  startedOn: raw.optText('inicio_operacao'),
);

Rate _rateOf(Item raw) =>
    Rate(name: raw.text('nome'), value: raw.decimal('valor'));

CptecDay _dayOf(Item raw) => CptecDay(
  date: raw.text('data'),
  condition: raw.text('condicao_desc'),
  min: raw.optInt('min'),
  max: raw.optInt('max'),
);

CptecForecast _forecastOf(Item raw) => CptecForecast(
  city: raw.text('cidade'),
  state: raw.text('estado'),
  updatedOn: raw.text('atualizado_em'),
  days: listOf('brasilApi.cptec', raw.array('clima'), _dayOf),
);

DddInfo _dddOf(Item raw) =>
    DddInfo(state: raw.text('state'), cities: raw.texts('cities'));

/// brasilApi.R17: `available` is true for AVAILABLE. Only the three statuses
/// the service gives are read.
DomainAvailability _availabilityOf(String fn, Item raw) {
  final status = raw.text('status');
  if (!const {'AVAILABLE', 'REGISTERED', 'UNAVAILABLE'}.contains(status)) {
    throw mismatch(fn);
  }
  return DomainAvailability(
    domain: raw.text('fqdn'),
    available: status == 'AVAILABLE',
  );
}

/// The CNPJ of one company, with its 14 digits (brasilApi.R3). A 400 is
/// `invalid_input`.
Future<CnpjInfo> cnpj(
  String cnpj, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'brasilApi.cnpj';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final key = _formOf(
    fn,
    'cnpj',
    'brasilApi.R3',
    trim(underCap(fn, 'cnpj', cnpj, rule: 'brasilApi.R3'))
        .replaceAll(_cnpjSeparators, ''),
    _fourteen,
  );
  final body = await getJson(
    client,
    '/api/cnpj/v1/$key',
    refusal: (field: 'cnpj', rule: 'brasilApi.R3'),
  );
  return _cnpjOf(Item(fn, body));
}

/// Every bank and payment institution, by ISPB (brasilApi.R5).
Future<List<Bank>> banks({
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'brasilApi.banks';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final body = await getJson(client, '/api/banks/v1');
  return listOf(fn, body, _bankOf)..sort((a, b) => a.ispb.compareTo(b.ispb));
}

/// The state and the cities of an area code, or null when there is no such
/// DDD (brasilApi.R6, R7). A 400 is `invalid_input`.
Future<DddInfo?> ddd(
  String ddd, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'brasilApi.ddd';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final key = _formOf(
    fn,
    'ddd',
    'brasilApi.R6',
    trim(underCap(fn, 'ddd', ddd, rule: 'brasilApi.R6')),
    _two,
  );
  return await recordOr404(
    client,
    '/api/ddd/v1/$key',
    _dddOf,
    refusal: (field: 'ddd', rule: 'brasilApi.R6'),
  );
}

/// The national holidays of [year], from 1900 to 2199 (brasilApi.R8, R9).
Future<List<Holiday>> holidays(
  int year, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'brasilApi.holidays';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  if (year < _yearFirst || year > _yearLast) {
    throw badArgument(fn, 'year', 'brasilApi.R8', 'year is outside 1900-2199');
  }
  final body = await getJson(client, '/api/feriados/v1/$year');
  return listOf(fn, body, _holidayOf)
    ..sort((a, b) => '${a.date} ${a.name}'.compareTo('${b.date} ${b.name}'));
}

/// The car brands of the FIPE table, by code (brasilApi.R10). The price lookup
/// is not specified.
Future<List<FipeBrand>> fipe({
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'brasilApi.fipe';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final body = await getJson(client, '/api/fipe/marcas/v1');
  return listOf(fn, body, _brandOf)..sort((a, b) => a.code.compareTo(b.code));
}

/// One book by its ISBN, with the hyphens and spaces removed (brasilApi.R11,
/// R12). A 400 is `invalid_input`.
Future<IsbnBook> isbn(
  String isbn, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'brasilApi.isbn';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final key = _formOf(
    fn,
    'isbn',
    'brasilApi.R11',
    trim(underCap(fn, 'isbn', isbn, rule: 'brasilApi.R11'))
        .replaceAll(_isbnSeparators, ''),
    _isbn,
  ).toUpperCase();
  final body = await getJson(
    client,
    '/api/isbn/v1/$key',
    refusal: (field: 'isbn', rule: 'brasilApi.R11'),
  );
  return _isbnOf(Item(fn, body));
}

/// One NCM code, or null when the code is not in the nomenclature
/// (brasilApi.R13, R14).
Future<NcmCode?> ncm(
  String code, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'brasilApi.ncm';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final key = _formOf(
    fn,
    'code',
    'brasilApi.R13',
    trim(underCap(fn, 'code', code, rule: 'brasilApi.R13')).replaceAll('.', ''),
    _eight,
  );
  return await recordOr404(client, '/api/ncm/v1/$key', _ncmOf);
}

/// The institutions that take part in Pix, by ISPB (brasilApi.R15).
Future<List<PixParticipant>> pixParticipants({
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'brasilApi.pixParticipants';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final body = await getJson(client, '/api/pix/v1/participants');
  return listOf(fn, body, _participantOf)
    ..sort((a, b) => a.ispb.compareTo(b.ispb));
}

/// Whether a `.br` [domain] is free to register (brasilApi.R16, R17). An
/// availability query, not RDAP.
Future<DomainAvailability> registroBrAvailability(
  String domain, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'brasilApi.registroBrAvailability';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  // Only ASCII capitals become small letters, as the TypeScript package does.
  final key = trim(underCap(fn, 'domain', domain, rule: 'brasilApi.R16'))
      .replaceAllMapped(_upper, (m) => m[0]!.toLowerCase());
  if (key.length > _domainLongest || !_domain.hasMatch(key)) {
    throw badArgument(
      fn,
      'domain',
      'brasilApi.R16',
      'domain is not a .br name',
    );
  }
  final body = await getJson(client, '/api/registrobr/v1/$key');
  return _availabilityOf(fn, Item(fn, body));
}

/// The reference rates and indexes, by name (brasilApi.R18).
Future<List<Rate>> rates({
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'brasilApi.rates';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final body = await getJson(client, '/api/taxas/v1', keepNumbers: true);
  return listOf(fn, body, _rateOf, numberKey: client.numberKey)
    ..sort((a, b) => a.name.compareTo(b.name));
}

/// The forecast of a CPTEC city by its city code, or null when there is no
/// such city (brasilApi.R19, R20).
Future<CptecForecast?> cptec(
  int cityId, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'brasilApi.cptec';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  if (cityId < 1 || cityId > _maxSafe) {
    throw badArgument(
      fn,
      'cityId',
      'brasilApi.R19',
      'cityId must be 1 or more',
    );
  }
  return await recordOr404(
    client,
    '/api/cptec/v1/clima/previsao/$cityId',
    _forecastOf,
  );
}
