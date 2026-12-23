import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'pixKey.isValid': [
    { label: '+5511987654321', patch: { value: '+5511987654321' } },
    { label: 'pix@bcb.gov.br', patch: { value: 'pix@bcb.gov.br' } },
  ],
  'pixKey.getInfo': [{ label: '52998224725', patch: { value: '52998224725' } }],
});
