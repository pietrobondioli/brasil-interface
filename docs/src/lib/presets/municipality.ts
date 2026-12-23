import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'municipality.getByCode': [
    { label: '3550308 (São Paulo)', patch: { value: '3550308' } },
    { label: '1400100 (Boa Vista)', patch: { value: '1400100' } },
  ],
  'municipality.getCodeByName': [
    { label: 'São Paulo / SP', patch: { value: 'São Paulo', uf: 'SP' } },
    { label: 'Boa Vista / RR', patch: { value: 'Boa Vista', uf: 'RR' } },
  ],
  'municipality.listByAreaCode': [{ label: '61 (Brasília)', patch: { value: '61' } }],
});
