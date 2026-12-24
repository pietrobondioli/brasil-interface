import type { PresetChip } from '../runner-presets';

export default (c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cpf.isValid': [
    { label: '724.245.617-70', patch: { value: '724.245.617-70' } },
    { label: '72424561771', patch: { value: '72424561771' } },
    { label: '11111111111', patch: { value: '11111111111' } },
  ],
  'cpf.format': [
    { label: '72424561770', patch: { value: '72424561770', obfuscate: false } },
    { label: c.masked ?? 'Masked', patch: { value: '72424561770', obfuscate: true } },
  ],
  'cpf.parse': [
    { label: '724.245.617-70', patch: { value: '724.245.617-70' } },
    { label: '123', patch: { value: '123' } },
  ],
  'cpf.getInfo': [
    { label: '724.245.617-70', patch: { value: '724.245.617-70' } },
    { label: '12345678900', patch: { value: '12345678900' } },
  ],
});
