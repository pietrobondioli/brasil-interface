import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'classTrib.isValid': [
    { label: '000001', patch: { value: '000001' } },
    { label: '000007', patch: { value: '000007' } },
  ],
  'classTrib.get': [{ label: '550029', patch: { value: '550029' } }],
});
