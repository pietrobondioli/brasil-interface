import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'gtin.isValid': [
    { label: '73513537', patch: { value: '73513537' } },
    { label: '6291041500214', patch: { value: '6291041500214' } },
  ],
  'gtin.getInfo': [{ label: '6291041500213', patch: { value: '6291041500213' } }],
});
