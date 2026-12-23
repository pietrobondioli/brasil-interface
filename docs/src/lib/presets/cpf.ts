import type { PresetChip } from '../runner-presets';

export default (c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cpf.isValid': [
    { label: '529.982.247-25', patch: { value: '529.982.247-25' } },
    { label: '52998224726', patch: { value: '52998224726' } },
    { label: '11111111111', patch: { value: '11111111111' } },
  ],
  'cpf.format': [
    { label: '52998224725', patch: { value: '52998224725', obfuscate: false } },
    { label: c.masked ?? 'Masked', patch: { value: '52998224725', obfuscate: true } },
  ],
  'cpf.parse': [
    { label: '529.982.247-25', patch: { value: '529.982.247-25' } },
    { label: '123', patch: { value: '123' } },
  ],
  'cpf.getInfo': [
    { label: '529.982.247-25', patch: { value: '529.982.247-25' } },
    { label: '12345678900', patch: { value: '12345678900' } },
  ],
});
