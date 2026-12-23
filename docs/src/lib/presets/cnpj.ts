import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cnpj.isValid': [
    { label: '12.ABC.345/01DE-35', patch: { value: '12.ABC.345/01DE-35' } },
    { label: '12.ABC.345/01DE-36', patch: { value: '12.ABC.345/01DE-36' } },
  ],
  'cnpj.format': [{ label: '12ABC34501DE35', patch: { value: '12ABC34501DE35' } }],
  'cnpj.parse': [{ label: '12.abc.345/01de-35', patch: { value: '12.abc.345/01de-35' } }],
  'cnpj.getInfo': [{ label: '12.ABC.345/01DE-35', patch: { value: '12.ABC.345/01DE-35' } }],
});
