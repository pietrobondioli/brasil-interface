import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'bank.getByCode': [
    { label: '001', patch: { value: '001' } },
    { label: '341', patch: { value: '341' } },
  ],
  'bank.getByIspb': [
    { label: '00000000', patch: { value: '00000000' } },
    { label: '60701190', patch: { value: '60701190' } },
  ],
});
