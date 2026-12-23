import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'caepf.isValid': [
    { label: '123.456.789/001-00', patch: { value: '123.456.789/001-00' } },
    { label: '123.456.789/001-01', patch: { value: '123.456.789/001-01' } },
  ],
  'caepf.format': [{ label: '12345678900100', patch: { value: '12345678900100' } }],
  'caepf.parse': [{ label: '123.456.789/001-00', patch: { value: '123.456.789/001-00' } }],
});
