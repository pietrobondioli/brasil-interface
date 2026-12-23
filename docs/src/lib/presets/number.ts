import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'number.convertToWords': [
    { label: '2', patch: { value: '2' } },
    { label: '0', patch: { value: '0' } },
    { label: '14 (catorze)', patch: { value: '14', fourteen: 'catorze' } },
  ],
});
