import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'serviceItem.isValid': [
    { label: '1.01', patch: { value: '1.01' } },
    { label: '3.01', patch: { value: '3.01' } },
  ],
  'serviceItem.get': [{ label: '1.03', patch: { value: '1.03' } }],
});
