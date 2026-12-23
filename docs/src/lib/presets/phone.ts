import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'phone.isValid': [
    { label: '(11) 99999-9999', patch: { value: '(11) 99999-9999' } },
    { label: '11 3333-3333', patch: { value: '11 3333-3333' } },
  ],
  'phone.format': [{ label: '1133333333', patch: { value: '1133333333' } }],
  'phone.removeInternationalDialingCode': [
    { label: '+55 11 99999-9999', patch: { value: '+55 11 99999-9999' } },
  ],
});
