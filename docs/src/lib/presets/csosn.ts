import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'csosn.isValid': [
    { label: '101', patch: { value: '101' } },
    { label: '104', patch: { value: '104' } },
  ],
});
