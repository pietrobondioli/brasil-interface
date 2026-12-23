import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'email.isValid': [
    { label: 'contato@example.com', patch: { value: 'contato@example.com' } },
    { label: 'user@-example.com', patch: { value: 'user@-example.com' } },
  ],
});
