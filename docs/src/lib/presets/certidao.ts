import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'certidao.format': [{ label: '1234562000000188', patch: { value: '1234562000000188' } }],
  'certidao.parse': [{ label: '123456.2.0000001-88', patch: { value: '123456.2.0000001-88' } }],
  'certidao.getInfo': [{ label: '123456.2.0000001-88', patch: { value: '123456.2.0000001-88' } }],
});
