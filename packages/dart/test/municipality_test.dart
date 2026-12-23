import 'package:brasil_interface/municipality.dart' as municipality;
import 'package:brasil_interface/src/generated/registry.dart';
import 'package:test/test.dart';

Matcher _error(municipality.ErrorKind kind, String rule) => throwsA(
  isA<municipality.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('municipality.')),
);

void main() {
  test('list gives the 5571 municipalities in code order', () {
    final everyone = municipality.list();

    expect(everyone, hasLength(5571));
    expect(everyone.first.code, '1100015');
    expect(everyone.first.name, "Alta Floresta D'Oeste");
    expect(everyone.first.uf, 'RO');
    expect(everyone.last.code, '5300108');
    expect(everyone.last.name, 'Brasília');
    expect(everyone.last.uf, 'DF');
  });

  test('list is reached through the registry', () {
    final rows = registry['municipality.list']!(
      [],
      const Options('municipality.list', {}),
    );

    expect(rows, hasLength(5571));
  });

  test('listByAreaCode gives the municipalities of the DDD in code order', () {
    final rows = municipality.listByAreaCode(' 69 ');

    expect(rows, hasLength(52));
    expect(rows.first.code, '1100015');
  });

  test(
    'listByAreaCode names R11 for a wrong shape and for a DDD outside the 67',
    () {
      expect(
        () => municipality.listByAreaCode('6'),
        _error(municipality.ErrorKind.invalidInput, 'municipality.R11'),
      );
      expect(
        () => municipality.listByAreaCode('10'),
        _error(municipality.ErrorKind.invalidInput, 'municipality.R11'),
      );
    },
  );
}
