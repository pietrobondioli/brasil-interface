import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'suframa.isValid': [
    { label: '200123459', patch: { value: '200123459' } },
    { label: '200123450', patch: { value: '200123450' } },
  ],
  'suframa.format': [{ label: '12345678', patch: { value: '12345678' } }],
  'suframa.parse': [{ label: '12345678', patch: { value: '12345678' } }],
});
