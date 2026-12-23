import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'iban.isValid': [
    { label: 'BR18 0036 0305 0000 1000 9795 493C 1', patch: { value: 'BR18 0036 0305 0000 1000 9795 493C 1' } },
    { label: 'BR1800360305000010009795493C1', patch: { value: 'BR1800360305000010009795493C1' } },
  ],
  'iban.format': [{ label: 'BR1800360305000010009795493C1', patch: { value: 'BR1800360305000010009795493C1' } }],
  'iban.parse': [{ label: 'BR1800360305000010009795493C1', patch: { value: 'BR1800360305000010009795493C1' } }],
  'iban.getInfo': [{ label: 'BR1800360305000010009795493C1', patch: { value: 'BR1800360305000010009795493C1' } }],
});
