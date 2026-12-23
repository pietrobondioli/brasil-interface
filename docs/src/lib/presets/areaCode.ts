import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'areaCode.getByMunicipalityCode': [
    { label: '3550308 (São Paulo)', patch: { value: '3550308' } },
    { label: '1400100 (Boa Vista)', patch: { value: '1400100' } },
  ],
  'areaCode.getInfo': [
    { label: '11', patch: { value: '11' } },
    { label: '61', patch: { value: '61' } },
  ],
  'areaCode.listByState': [{ label: 'SP', patch: { uf: 'SP' } }],
});
