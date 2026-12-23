import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'date.convertToWords': [
    { label: '2024-03-02', patch: { value: '2024-03-02' } },
    { label: '2024-01-01', patch: { value: '2024-01-01' } },
  ],
  'date.isHoliday': [
    { label: '2026-07-09 (SP)', patch: { value: '2026-07-09', uf: 'SP' } },
    { label: '2026-07-09 (BR)', patch: { value: '2026-07-09', uf: '' } },
    { label: '2026-12-25 (BR)', patch: { value: '2026-12-25', uf: '' } },
  ],
  'date.getHolidays': [
    { label: '2026 (SP)', patch: { year: '2026', uf: 'SP' } },
    { label: '2026 (BR)', patch: { year: '2026', uf: '' } },
  ],
});
