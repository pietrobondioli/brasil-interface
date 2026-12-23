import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'cns.isValid': [
    { label: '898001161218361', patch: { value: '898001161218361' } },
    { label: '900012345678906', patch: { value: '900012345678906' } },
  ],
  'cns.format': [{ label: '898001161218361', patch: { value: '898001161218361' } }],
  'cns.parse': [{ label: '898001161218361', patch: { value: '898001161218361' } }],
});
