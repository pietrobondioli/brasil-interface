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
  'date.isBusinessDay': [
    { label: '2026-12-25 (BR)', patch: { value: '2026-12-25', uf: '' } },
    { label: '2026-12-28 (BR)', patch: { value: '2026-12-28', uf: '' } },
    { label: '2026-07-09 (SP)', patch: { value: '2026-07-09', uf: 'SP' } },
  ],
  'date.addBusinessDays': [
    { label: '2026-12-24 + 1 (BR)', patch: { value: '2026-12-24', n: '1', uf: '' } },
    { label: '2026-12-24 + 5 (BR)', patch: { value: '2026-12-24', n: '5', uf: '' } },
  ],
  'date.subBusinessDays': [
    { label: '2026-12-28 - 1 (BR)', patch: { value: '2026-12-28', n: '1', uf: '' } },
    { label: '2026-12-28 - 5 (BR)', patch: { value: '2026-12-28', n: '5', uf: '' } },
  ],
  'date.differenceInBusinessDays': [
    { label: '2026-12-24 to 2026-12-28 (BR)', patch: { value: '2026-12-24', endDate: '2026-12-28', uf: '' } },
    { label: '2026-12-28 to 2026-12-24 (BR)', patch: { value: '2026-12-28', endDate: '2026-12-24', uf: '' } },
  ],
});
