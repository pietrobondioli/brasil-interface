import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'legalProcess.isValid': [
    { label: '7244320-69.2025.1.00.0000', patch: { value: '7244320-69.2025.1.00.0000' } },
    { label: '7244320-00.2025.1.00.0000', patch: { value: '7244320-00.2025.1.00.0000' } },
  ],
  'legalProcess.format': [{ label: '72443206920251000000', patch: { value: '72443206920251000000' } }],
  'legalProcess.parse': [{ label: '7244320-69.2025.1.00.0000', patch: { value: '7244320-69.2025.1.00.0000' } }],
  'legalProcess.getInfo': [{ label: '7244320-69.2025.1.00.0000', patch: { value: '7244320-69.2025.1.00.0000' } }],
});
