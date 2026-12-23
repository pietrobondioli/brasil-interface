import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cid10.isValid': [
    { label: 'A00.0', patch: { value: 'A00.0' } },
    { label: 'A000', patch: { value: 'A000' } },
  ],
  'cid10.format': [{ label: 'A000', patch: { value: 'A000' } }],
  'cid10.parse': [{ label: 'A00.0', patch: { value: 'A00.0' } }],
  'cid10.get': [{ label: 'A00.0', patch: { value: 'A00.0' } }],
});
