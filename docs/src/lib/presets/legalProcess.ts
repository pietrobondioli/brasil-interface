import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'legalProcess.isValid': [
    { label: '8018547-86.2025.1.00.0000', patch: { value: '8018547-86.2025.1.00.0000' } },
    { label: '8018547-17.2025.1.00.0000', patch: { value: '8018547-17.2025.1.00.0000' } },
  ],
  'legalProcess.format': [{ label: '80185478620251000000', patch: { value: '80185478620251000000' } }],
  'legalProcess.parse': [{ label: '8018547-86.2025.1.00.0000', patch: { value: '8018547-86.2025.1.00.0000' } }],
  'legalProcess.getInfo': [{ label: '8018547-86.2025.1.00.0000', patch: { value: '8018547-86.2025.1.00.0000' } }],
});
