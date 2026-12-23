import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'licensePlate.isValid': [
    { label: 'ABC1D23', patch: { value: 'ABC1D23' } },
    { label: 'ABC-1234', patch: { value: 'ABC-1234' } },
    { label: 'AB1C234', patch: { value: 'AB1C234' } },
  ],
  'licensePlate.format': [
    { label: 'ABC1234', patch: { value: 'ABC1234' } },
    { label: 'ABC1D23', patch: { value: 'ABC1D23' } },
  ],
  'licensePlate.getFormat': [
    { label: 'ABC-1234', patch: { value: 'ABC-1234' } },
    { label: 'ABC1D23', patch: { value: 'ABC1D23' } },
  ],
  'licensePlate.convertToMercosul': [{ label: 'ABC-1234', patch: { value: 'ABC-1234' } }],
  'licensePlate.parse': [{ label: 'abc-1d23', patch: { value: 'abc-1d23' } }],
});
