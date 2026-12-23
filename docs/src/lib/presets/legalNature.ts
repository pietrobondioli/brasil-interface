import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'legalNature.isValid': [
    { label: '206-2', patch: { value: '206-2' } },
    { label: '2063', patch: { value: '2063' } },
  ],
  'legalNature.format': [{ label: '2062', patch: { value: '2062' } }],
  'legalNature.parse': [{ label: '206-2', patch: { value: '206-2' } }],
  'legalNature.get': [
    { label: '206-2', patch: { value: '206-2' } },
    { label: '2063', patch: { value: '2063' } },
  ],
  'legalNature.getDescription': [{ label: '1015', patch: { value: '1015' } }],
  'legalNature.listByCategory': [
    { label: '5', patch: { value: '5' } },
    { label: '6', patch: { value: '6' } },
  ],
});
