import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'pis.isValid': [
    { label: '120.5641.284-7', patch: { value: '120.5641.284-7' } },
    { label: '120.5641.284-8', patch: { value: '120.5641.284-8' } },
  ],
  'pis.format': [{ label: '12056412847', patch: { value: '12056412847' } }],
  'pis.parse': [{ label: '120.5641.284-7', patch: { value: '120.5641.284-7' } }],
});
