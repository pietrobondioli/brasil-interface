import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cest.format': [{ label: '0100100', patch: { value: '0100100' } }],
  'cest.parse': [{ label: '01.001.00', patch: { value: '01.001.00' } }],
});
