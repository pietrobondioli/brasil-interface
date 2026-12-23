import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'rg.isValid': [
    { label: '12.030.001-1 (SP)', patch: { value: '12.030.001-1', uf: 'SP' } },
    { label: '2.799.811-1 (RJ)', patch: { value: '2.799.811-1', uf: 'RJ' } },
    { label: 'M27998111 (MG)', patch: { value: 'M27998111', uf: 'MG' } },
  ],
  'rg.format': [
    { label: '120300011 (SP)', patch: { value: '120300011', uf: 'SP' } },
    { label: '27998111 (MG)', patch: { value: '27998111', uf: 'MG' } },
  ],
  'rg.parse': [{ label: '12.030.001-1 (SP)', patch: { value: '12.030.001-1', uf: 'SP' } }],
});
