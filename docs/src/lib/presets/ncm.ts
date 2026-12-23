import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'ncm.isValid': [
    { label: '0101.21.00', patch: { value: '0101.21.00' } },
    { label: '0101.21', patch: { value: '0101.21' } },
  ],
  'ncm.format': [{ label: '01012100', patch: { value: '01012100' } }],
  'ncm.parse': [{ label: '0101.21.00', patch: { value: '0101.21.00' } }],
});
