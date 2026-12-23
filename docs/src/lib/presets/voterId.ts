import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'voterId.isValid': [
    { label: '000000000191', patch: { value: '000000000191', mode: 'permissive' } },
    { label: '123456789012', patch: { value: '123456789012', mode: 'permissive' } },
  ],
  'voterId.parse': [{ label: '0000 0000 0191', patch: { value: '0000 0000 0191' } }],
  'voterId.getInfo': [{ label: '000000000191', patch: { value: '000000000191' } }],
});
