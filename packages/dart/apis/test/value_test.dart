import 'package:brasil_interface_apis/bcb_sgs.dart' as bcb_sgs;
import 'package:brasil_interface_apis/ibge.dart' as ibge;
import 'package:test/test.dart';

void main() {
  test('series points and IBGE values print their name and fields', () {
    const point = bcb_sgs.SeriesPoint(date: '2024-01-02', value: '-0.83');
    expect(point.toString(), 'SeriesPoint(date: 2024-01-02, value: -0.83)');

    const region = ibge.Region(ibgeCode: '3', code: 'SE', name: 'Sudeste');
    expect(region.toString(), 'Region(ibgeCode: 3, code: SE, name: Sudeste)');

    const state = ibge.State(
      ibgeCode: '35',
      uf: 'SP',
      name: 'São Paulo',
      region: region,
    );
    expect(state.toString(), contains('State(ibgeCode: 35, uf: SP'));

    const municipality = ibge.Municipality(
      ibgeCode: '3550308',
      name: 'São Paulo',
      uf: 'SP',
    );
    expect(
      municipality.toString(),
      startsWith('Municipality(ibgeCode: 3550308'),
    );

    const cnae = ibge.CnaeSubclass(
      code: '0111301',
      description: 'Cultivo de arroz',
      classCode: '01113',
      observations: ['a', 'b'],
    );
    expect(cnae.toString(), contains('observations: [a, b]'));
  });
}
