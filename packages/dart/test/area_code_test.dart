import 'package:brasil_interface/area_code.dart' as area_code;
import 'package:test/test.dart';

Matcher _error(area_code.ErrorKind kind, String rule) => throwsA(
  isA<area_code.BrasilInterfaceException>()
      .having((e) => e.kind, 'kind', kind)
      .having((e) => e.rule, 'rule', rule)
      .having((e) => e.function, 'function', startsWith('areaCode.')),
);

void main() {
  test('getByMunicipalityCode gives the DDD after normalisation', () {
    expect(area_code.getByMunicipalityCode('1100015'), '69');
    expect(area_code.getByMunicipalityCode(' 5300 108 '), '61');
  });

  test('getByMunicipalityCode is null for an absent or malformed code', () {
    expect(area_code.getByMunicipalityCode('9999999'), isNull);
    expect(area_code.getByMunicipalityCode('110001'), isNull);
  });

  test('getInfo gives the DDD and its sorted UFs', () {
    final info = area_code.getInfo('61');

    expect(info.ddd, '61');
    expect(info.states, ['DF', 'GO']);
    expect(area_code.getInfo('11').states, ['SP']);
  });

  test(
    'getInfo names R4 for a wrong shape and R1 for a DDD outside the 67',
    () {
      expect(
        () => area_code.getInfo('1'),
        _error(area_code.ErrorKind.invalidInput, 'areaCode.R4'),
      );
      expect(
        () => area_code.getInfo('10'),
        _error(area_code.ErrorKind.invalidInput, 'areaCode.R1'),
      );
    },
  );

  test('listByState gives the sorted DDDs of the UF', () {
    expect(area_code.listByState('df'), ['61']);
    expect(area_code.listByState('SP').first, '11');
  });

  test('listByState raises invalid_argument naming uf for an unknown UF', () {
    expect(
      () => area_code.listByState('XX'),
      throwsA(
        isA<area_code.BrasilInterfaceException>()
            .having((e) => e.kind, 'kind', area_code.ErrorKind.invalidArgument)
            .having((e) => e.rule, 'rule', 'C-NORM-9')
            .having((e) => e.field, 'field', 'uf'),
      ),
    );
  });
}
