import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cei.isValid': [
    { label: '21.234.56789/16', patch: { value: '21.234.56789/16' } },
    { label: '212345678917', patch: { value: '212345678917' } },
  ],
  'cei.format': [{ label: '212345678916', patch: { value: '212345678916' } }],
  'cei.parse': [{ label: '21.234.56789/16', patch: { value: '21.234.56789/16' } }],
});
