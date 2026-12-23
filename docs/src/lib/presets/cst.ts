import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cst.isValid': [
    { label: '102', patch: { value: '102' } },
    { label: '052', patch: { value: '052' } },
  ],
});
