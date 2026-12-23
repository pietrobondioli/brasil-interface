import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cnae.isValid': [
    { label: '4929902', patch: { value: '4929902' } },
    { label: '0111300', patch: { value: '0111300' } },
  ],
  'cnae.format': [{ label: '4929902', patch: { value: '4929902' } }],
  'cnae.parse': [{ label: '4929-9/02', patch: { value: '4929-9/02' } }],
  'cnae.get': [{ label: '4929902', patch: { value: '4929902' } }],
});
