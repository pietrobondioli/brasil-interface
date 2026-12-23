import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cfop.isValid': [
    { label: '5.102', patch: { value: '5.102' } },
    { label: '5.900', patch: { value: '5.900' } },
  ],
  'cfop.format': [{ label: '5102', patch: { value: '5102' } }],
  'cfop.parse': [{ label: '5.102', patch: { value: '5.102' } }],
  'cfop.get': [{ label: '1.101', patch: { value: '1.101' } }],
});
