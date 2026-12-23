import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cep.isValid': [
    { label: '01310-100', patch: { value: '01310-100' } },
    { label: '1310100', patch: { value: '1310100' } },
  ],
  'cep.format': [{ label: '01310100', patch: { value: '01310100' } }],
  'cep.parse': [{ label: '01310-100', patch: { value: '01310-100' } }],
  'cep.getState': [{ label: '01310-100 (SP)', patch: { value: '01310-100' } }],
});
