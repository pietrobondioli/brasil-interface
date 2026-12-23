import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'creditCard.isValid': [
    { label: '4242424242424242', patch: { value: '4242424242424242' } },
    { label: '4242 4242 4242 4243', patch: { value: '4242 4242 4242 4243' } },
  ],
});
