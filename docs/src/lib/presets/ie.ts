import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'ie.isValid': [
    { label: '110.042.490.114 (SP)', patch: { value: '110.042.490.114', uf: 'SP', mode: 'permissive' } },
    { label: '110.042.490.115 (SP)', patch: { value: '110.042.490.115', uf: 'SP', mode: 'permissive' } },
  ],
  'ie.format': [{ label: '110042490114 (SP)', patch: { value: '110042490114', uf: 'SP' } }],
  'ie.parse': [{ label: '110.042.490.114 (SP)', patch: { value: '110.042.490.114', uf: 'SP' } }],
  'ie.generate': [{ label: 'SP, formatted', patch: { uf: 'SP', formatted: true } }],
});
