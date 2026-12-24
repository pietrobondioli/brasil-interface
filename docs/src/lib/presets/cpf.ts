import type { PresetChip } from '../runner-presets';

export default (c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cpf.isValid': [
    { label: '172.868.097-25', patch: { value: '172.868.097-25' } },
    { label: '17286809726', patch: { value: '17286809726' } },
    { label: '11111111111', patch: { value: '11111111111' } },
  ],
  'cpf.format': [
    { label: '17286809725', patch: { value: '17286809725', obfuscate: false } },
    { label: c.masked ?? 'Masked', patch: { value: '17286809725', obfuscate: true } },
  ],
  'cpf.parse': [
    { label: '172.868.097-25', patch: { value: '172.868.097-25' } },
    { label: '123', patch: { value: '123' } },
  ],
  'cpf.getInfo': [
    { label: '172.868.097-25', patch: { value: '172.868.097-25' } },
    { label: '12345678900', patch: { value: '12345678900' } },
  ],
});
