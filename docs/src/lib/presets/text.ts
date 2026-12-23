import type { PresetChip } from '../runner-presets';

export default (_c: Record<string, string>): Record<string, PresetChip[]> => ({
  'text.capitalize': [
    { label: 'josé da silva', patch: { value: 'josé da silva' } },
    { label: 'ação', patch: { value: 'ação' } },
  ],
  'text.removeAccents': [
    { label: 'José da Silva', patch: { value: 'José da Silva' } },
    { label: 'ação ÇÃO', patch: { value: 'ação ÇÃO' } },
  ],
});
