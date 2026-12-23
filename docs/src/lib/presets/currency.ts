import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'currency.format': [
    { label: '1234.56', patch: { value: '1234.56' } },
    { label: '0.99', patch: { value: '0.99' } },
    { label: '1234,56', patch: { value: '1234,56' } },
  ],
  'currency.convertToWords': [
    { label: '1234.56', patch: { value: '1234.56', fourteen: 'quatorze' } },
    { label: '14.00 (catorze)', patch: { value: '14.00', fourteen: 'catorze' } },
  ],
  'currency.parse': [
    { label: 'R$ 1.234,56', patch: { value: 'R$ 1.234,56' } },
    { label: '0,50', patch: { value: '0,50' } },
  ],
});
