import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'passport.isValid': [
    { label: 'CS265436', patch: { value: 'CS265436' } },
    { label: 'cs 265436', patch: { value: 'cs 265436' } },
    { label: 'C5265436', patch: { value: 'C5265436' } },
  ],
  'passport.format': [
    { label: 'cs 265436', patch: { value: 'cs 265436' } },
    { label: 'CS26543', patch: { value: 'CS26543' } },
  ],
  'passport.parse': [
    { label: 'AB 123456', patch: { value: 'AB 123456' } },
    { label: '1H123456', patch: { value: '1H123456' } },
  ],
});
