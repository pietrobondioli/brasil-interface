import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'legalProcess.isValid': [
    { label: '0122386-69.2025.1.00.0000', patch: { value: '0122386-69.2025.1.00.0000' } },
    { label: '0122386-00.2025.1.00.0000', patch: { value: '0122386-00.2025.1.00.0000' } },
  ],
  'legalProcess.format': [{ label: '01223866920251000000', patch: { value: '01223866920251000000' } }],
  'legalProcess.parse': [{ label: '0122386-69.2025.1.00.0000', patch: { value: '0122386-69.2025.1.00.0000' } }],
  'legalProcess.getInfo': [{ label: '0122386-69.2025.1.00.0000', patch: { value: '0122386-69.2025.1.00.0000' } }],
});
