import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cep.isValid': [
    { label: '01310-100', patch: { value: '01310-100' } },
    { label: '1310100', patch: { value: '1310100' } },
  ],
  'cep.format': [{ label: '01310100', patch: { value: '01310100' } }],
});
