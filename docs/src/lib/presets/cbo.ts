import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cbo.isValid': [
    { label: '010105', patch: { value: '010105' } },
    { label: '0101-05', patch: { value: '0101-05' } },
  ],
  'cbo.format': [{ label: '612510', patch: { value: '612510' } }],
  'cbo.parse': [{ label: '0101-05', patch: { value: '0101-05' } }],
  'cbo.get': [{ label: '251205', patch: { value: '251205' } }],
});
