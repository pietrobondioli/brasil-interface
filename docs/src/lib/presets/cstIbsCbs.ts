import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cstIbsCbs.isValid': [
    { label: '830', patch: { value: '830' } },
    { label: '001', patch: { value: '001' } },
  ],
  'cstIbsCbs.get': [{ label: '410', patch: { value: '410' } }],
});
