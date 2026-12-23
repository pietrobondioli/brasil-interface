import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'nbs.isValid': [
    { label: '1.0101.11.00', patch: { value: '1.0101.11.00' } },
    { label: '1.0402.11.10', patch: { value: '1.0402.11.10' } },
  ],
  'nbs.format': [{ label: '101011100', patch: { value: '101011100' } }],
  'nbs.parse': [{ label: '1.0101.11.00', patch: { value: '1.0101.11.00' } }],
  'nbs.get': [{ label: '1.0101.11.00', patch: { value: '1.0101.11.00' } }],
});
