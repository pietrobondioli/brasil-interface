import { type PresetChip, BOLETO_47 } from '../runner-presets';

export default (c: Record<string, string>): Record<string, PresetChip[]> => ({
  'boleto.isValid': [
    { label: c.boleto47 ?? 'Boleto 47', patch: { value: BOLETO_47 } },
    { label: c.badDv ?? 'Bad DV', patch: { value: `${BOLETO_47.slice(0, -1)}9` } },
  ],
  'boleto.parse': [{ label: c.boleto47 ?? 'Boleto 47', patch: { value: BOLETO_47 } }],
  'boleto.getInfo': [{ label: c.boletoDate ?? 'Boleto 47', patch: { value: BOLETO_47, asOf: '2025-02-22' } }],
  'boleto.format': [{ label: c.boleto44 ?? 'Barcode 44', patch: { value: BOLETO_47.slice(0, 44) } }],
});
