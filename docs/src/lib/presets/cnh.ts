import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cnh.isValid': [
    { label: '89389831351', patch: { value: '89389831351' } },
    { label: '12345678900', patch: { value: '12345678900' } },
  ],
  'cnh.parse': [{ label: '893 898 313 51', patch: { value: '893 898 313 51' } }],
});
