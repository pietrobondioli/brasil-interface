/// IBGE localities and CNAE: the states, regions, municipalities and CNAE
/// subclasses of the IBGE public APIs. Network: the default host is
/// `servicodados.ibge.gov.br`.
///
/// {@canonicalFor errors.BrasilInterfaceApiException}
/// {@canonicalFor errors.ErrorKind}
///
/// Import with a prefix:
/// `import 'package:brasil_interface_apis/ibge.dart' as ibge;`
library;

import 'package:brasil_interface_apis/src/http.dart';
import 'package:brasil_interface_apis/src/text.dart';

export 'package:brasil_interface_apis/src/errors.dart'
    show BrasilInterfaceApiException, ErrorKind;

/// A macro region (ibge.R7).
final class Region {
  /// Creates a region.
  const new({required this.ibgeCode, required this.code, required this.name});

  /// The IBGE id, as text.
  final String ibgeCode;

  /// The sigla of the region, for example `CO`.
  final String code;

  /// The name of the region.
  final String name;

  @override
  String toString() => 'Region(ibgeCode: $ibgeCode, code: $code, name: $name)';
}

/// A federative unit (ibge.R7).
final class State {
  /// Creates a state.
  const new({
    required this.ibgeCode,
    required this.uf,
    required this.name,
    required this.region,
  });

  /// The IBGE id, as text.
  final String ibgeCode;

  /// The two-letter UF (sigla).
  final String uf;

  /// The name of the state.
  final String name;

  /// The macro region of the state.
  final Region region;

  @override
  String toString() =>
      'State(ibgeCode: $ibgeCode, uf: $uf, name: $name, '
      'region: $region)';
}

/// A municipality (ibge.R8).
final class Municipality {
  /// Creates a municipality.
  const new({required this.ibgeCode, required this.name, required this.uf});

  /// The 7-digit IBGE code, as text.
  final String ibgeCode;

  /// The name of the municipality.
  final String name;

  /// The UF of the intermediate region (sigla).
  final String uf;

  @override
  String toString() =>
      'Municipality(ibgeCode: $ibgeCode, name: $name, uf: $uf)';
}

/// A CNAE subclass (ibge.R9).
final class CnaeSubclass {
  /// Creates a subclass.
  const new({
    required this.code,
    required this.description,
    required this.classCode,
    required this.observations,
  });

  /// The 7-digit code of the subclass.
  final String code;

  /// The description of the subclass.
  final String description;

  /// The code of its class.
  final String classCode;

  /// The observations, as the API gives them.
  final List<String> observations;

  @override
  String toString() =>
      'CnaeSubclass(code: $code, description: $description, '
      'classCode: $classCode, observations: $observations)';
}

const String _baseUrl = 'https://servicodados.ibge.gov.br';
const int _maxSafe = 9007199254740991;

/// One object of a reply. A missing field or one of the wrong type is
/// `upstream` (ibge.R12).
final class _Item {
  new(this._fn, Object? value) : _fields = _mapOf(_fn, value);

  final String _fn;
  final Map<String, Object?> _fields;

  _Item item(String name) => _Item(_fn, _fields[name]);

  String text(String name) => _textOf(_fn, _fields[name]);

  List<String> texts(String name) => [
    for (final t in _arrayOf(_fn, _fields[name])) _textOf(_fn, t),
  ];

  /// The `id`, as text. The API writes it as a number or as text.
  String id() {
    final v = _fields['id'];
    if (v is num && v.abs() <= _maxSafe && v == v.truncate()) {
      return '${v.toInt()}';
    }
    return _textOf(_fn, v);
  }
}

Map<String, Object?> _mapOf(String fn, Object? value) {
  if (value is Map<String, Object?>) return value;
  throw mismatch(fn);
}

String _textOf(String fn, Object? value) {
  if (value is String) return value;
  throw mismatch(fn);
}

List<Object?> _arrayOf(String fn, Object? value) {
  if (value is List<Object?>) return value;
  throw mismatch(fn);
}

List<T> _listOf<T>(String fn, Object? body, T Function(_Item) read) {
  return [for (final item in _arrayOf(fn, body)) read(_Item(fn, item))];
}

/// A record, or null for the empty list the API gives for an unknown code
/// (ibge.R11).
T? _oneOf<T>(String fn, Object? body, T Function(_Item) read) {
  if (body is List<Object?> && body.isEmpty) return null;
  return read(_Item(fn, body));
}

Region _regionOf(_Item raw) {
  return Region(
    ibgeCode: raw.id(),
    code: raw.text('sigla'),
    name: raw.text('nome'),
  );
}

State _stateOf(_Item raw) {
  return State(
    ibgeCode: raw.id(),
    uf: raw.text('sigla'),
    name: raw.text('nome'),
    region: _regionOf(raw.item('regiao')),
  );
}

/// The UF is read under `regiao-imediata`: `microrregiao` is null for some
/// municipalities (ibge.R8).
Municipality _municipalityOf(_Item raw) {
  final uf = raw
      .item('regiao-imediata')
      .item('regiao-intermediaria')
      .item('UF');
  return Municipality(
    ibgeCode: raw.id(),
    name: raw.text('nome'),
    uf: uf.text('sigla'),
  );
}

CnaeSubclass _cnaeOf(_Item raw) {
  return CnaeSubclass(
    code: raw.id(),
    description: raw.text('descricao'),
    classCode: raw.item('classe').id(),
    observations: raw.texts('observacoes'),
  );
}

/// The 27 states and their regions, by UF (ibge.R10).
Future<List<State>> listStates({
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'ibge.listStates';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final body = await getJson(client, '/api/v1/localidades/estados');
  return _listOf(fn, body, _stateOf)..sort((a, b) => a.uf.compareTo(b.uf));
}

/// The five regions, by code (ibge.R10).
Future<List<Region>> listRegions({
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'ibge.listRegions';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final body = await getJson(client, '/api/v1/localidades/regioes');
  return _listOf(fn, body, _regionOf)..sort((a, b) => a.code.compareTo(b.code));
}

/// The municipalities of [uf], by IBGE code (ibge.R10). Throws
/// `invalid_argument` for a bad UF, before any request.
Future<List<Municipality>> listMunicipalities(
  String uf, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'ibge.listMunicipalities';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final body = await getJson(
    client,
    '/api/v1/localidades/estados/${ufOf(fn, uf)}/municipios',
  );
  return _listOf(fn, body, _municipalityOf)
    ..sort((a, b) => a.ibgeCode.compareTo(b.ibgeCode));
}

/// A municipality by its 7-digit IBGE code, or null when IBGE has none with
/// that code (ibge.R11). Throws `invalid_argument` for a malformed code.
Future<Municipality?> getMunicipality(
  String code, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'ibge.getMunicipality';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final body = await getJson(
    client,
    '/api/v1/localidades/municipios/${codeOf(fn, code)}',
  );
  return _oneOf(fn, body, _municipalityOf);
}

/// A CNAE subclass by its 7-digit code, or null when IBGE has none with that
/// code (ibge.R11). Throws `invalid_argument` for a malformed code.
Future<CnaeSubclass?> getCnae(
  String code, {
  String? baseUrl,
  Duration timeout = const Duration(seconds: 10),
  String? userAgent,
}) async {
  const fn = 'ibge.getCnae';
  final client = clientOf(
    fn,
    _baseUrl,
    baseUrl: baseUrl,
    timeout: timeout,
    userAgent: userAgent,
  );
  final body = await getJson(
    client,
    '/api/v2/cnae/subclasses/${codeOf(fn, code)}',
  );
  return _oneOf(fn, body, _cnaeOf);
}
