import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'vin.isValid': [
    { label: '1M8GDM9AXKP042788', patch: { value: '1M8GDM9AXKP042788', mode: 'strict' } },
    { label: '1M8GDM9A0KP042788', patch: { value: '1M8GDM9A0KP042788', mode: 'permissive' } },
  ],
});
