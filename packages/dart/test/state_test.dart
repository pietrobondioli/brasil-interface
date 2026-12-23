import 'package:brasil_interface/state.dart' as state;
import 'package:test/test.dart';

Matcher _error(state.ErrorKind kind, String fn, String rule, String? field) =>
    throwsA(
      isA<state.BrasilInterfaceException>()
          .having((e) => e.kind, 'kind', kind)
          .having((e) => e.function, 'function', fn)
          .having((e) => e.rule, 'rule', rule)
          .having((e) => e.field, 'field', field),
    );

void main() {
  test('getByIbgeCode gives the row for a 2-digit code, none otherwise', () {
    final sp = state.getByIbgeCode('35')!;
    expect(sp.uf, 'SP');
    expect(sp.name, 'São Paulo');
    expect(sp.region, 'SE');
    expect(state.getByIbgeCode('99'), isNull);
    expect(state.getByIbgeCode('3'), isNull);
    expect(state.getByIbgeCode('003'), isNull);
    expect(state.getByIbgeCode('SP'), isNull);
    expect(state.getByIbgeCode(''), isNull);
    expect(state.getByIbgeCode('35${' ' * 300}'), isNull);
  });

  test('getNameByCode gives the name, none for a code with no row', () {
    expect(state.getNameByCode('35'), 'São Paulo');
    expect(state.getNameByCode('99'), isNull);
  });

  test('getCodeByName ignores accents, case and repeated spaces', () {
    expect(state.getCodeByName('Pará'), '15');
    expect(state.getCodeByName('para'), '15');
    expect(state.getCodeByName('sao  paulo'), '35');
    expect(state.getCodeByName('  São   Paulo '), '35');
    expect(state.getCodeByName('Par'), isNull);
    expect(state.getCodeByName(''), isNull);
    expect(state.getCodeByName('Fernando de Noronha'), isNull);
  });

  test('getTimezone gives the -HH:MM offset of the UF', () {
    expect(state.getTimezone('AC'), '-05:00');
    expect(state.getTimezone('DF'), '-03:00');
    expect(state.getTimezone('MS'), '-04:00');
    expect(state.getTimezone(' sp '), '-03:00');
    expect(state.getTimezone('SP${' ' * 300}'), '-03:00');
  });

  test(
    'getTimezone raises unsupported for AM and invalid_argument for a bad UF',
    () {
      expect(
        () => state.getTimezone('AM'),
        _error(
          state.ErrorKind.unsupported,
          'state.getTimezone',
          'state.R11',
          null,
        ),
      );
      expect(
        () => state.getTimezone('XX'),
        _error(
          state.ErrorKind.invalidArgument,
          'state.getTimezone',
          'state.R5',
          'uf',
        ),
      );
    },
  );

  test('getCapital gives the capital municipality, AM included', () {
    expect(state.getCapital('SP'), 'São Paulo');
    expect(state.getCapital('DF'), 'Brasília');
    expect(state.getCapital('AC'), 'Rio Branco');
    expect(state.getCapital('AM'), 'Manaus');
    expect(state.getCapital(' sp '), 'São Paulo');
  });

  test('getCapital raises invalid_argument for an unknown UF', () {
    expect(
      () => state.getCapital('XX'),
      _error(
        state.ErrorKind.invalidArgument,
        'state.getCapital',
        'state.R5',
        'uf',
      ),
    );
  });

  test('list gives the 27 UFs in IBGE code order', () {
    final all = state.list();
    expect(all, hasLength(27));
    expect(all.first.uf, 'RO');
    expect(all.last.uf, 'DF');
    final codes = [for (final s in all) s.ibgeCode];
    expect(codes, [...codes]..sort());
  });

  test('listByRegion gives the UFs of one region, trimmed and upper-cased', () {
    expect(
      [for (final s in state.listByRegion('SE')) s.uf],
      ['MG', 'ES', 'RJ', 'SP'],
    );
    expect(state.listByRegion(' n '), hasLength(7));
    expect(state.listByRegion('N${' ' * 300}'), hasLength(7));
  });

  test('listByRegion raises invalid_argument for a region that is not one', () {
    for (final region in ['XX', 'ñ', '', '1']) {
      expect(
        () => state.listByRegion(region),
        _error(
          state.ErrorKind.invalidArgument,
          'state.listByRegion',
          'state.R6',
          'region',
        ),
        reason: region,
      );
    }
  });

  test('getRegions gives the five regions in code order', () {
    final regions = state.getRegions();
    expect([for (final r in regions) r.code], ['CO', 'N', 'NE', 'S', 'SE']);
    expect(regions.last.name, 'Sudeste');
  });
}
