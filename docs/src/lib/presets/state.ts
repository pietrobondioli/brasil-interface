import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'state.getByIbgeCode': [
    { label: '35 (São Paulo)', patch: { value: '35' } },
    { label: '53 (Distrito Federal)', patch: { value: '53' } },
    { label: '99', patch: { value: '99' } },
  ],
  'state.getNameByCode': [
    { label: '35 (São Paulo)', patch: { value: '35' } },
    { label: '11 (Rondônia)', patch: { value: '11' } },
  ],
  'state.getCodeByName': [
    { label: 'Pará', patch: { value: 'Pará' } },
    { label: 'sao  paulo', patch: { value: 'sao  paulo' } },
  ],
  'state.getTimezone': [
    { label: 'SP', patch: { value: 'SP' } },
    { label: 'AC', patch: { value: 'AC' } },
    { label: 'AM', patch: { value: 'AM' } },
  ],
  'state.listByRegion': [
    { label: 'SE', patch: { value: 'SE' } },
    { label: 'CO', patch: { value: 'CO' } },
    { label: 'XX', patch: { value: 'XX' } },
  ],
});
