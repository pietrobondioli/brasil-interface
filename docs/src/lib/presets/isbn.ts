import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'isbn.isValid': [
    { label: '978-92-95055-12-4', patch: { value: '978-92-95055-12-4' } },
    { label: '9780306406158', patch: { value: '9780306406158' } },
  ],
  'isbn.format': [{ label: '978-92-95055-12-4', patch: { value: '978-92-95055-12-4' } }],
  'isbn.parse': [{ label: '978 92 95055 12 4', patch: { value: '978 92 95055 12 4' } }],
  'isbn.getInfo': [{ label: '9780306406157', patch: { value: '9780306406157' } }],
});
