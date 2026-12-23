import type { Locale } from './catalog';
import type { RunInput } from './runner';

export interface PresetChip {
  label: string;
  patch: Partial<RunInput>;
}

export const PIX_STATIC =
  '00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-4266554400005204000053039865802BR5913Fulano de Tal6008BRASILIA62070503***63041D3D';

export const BOLETO_47 = '00190000090123456789701234567897610000000012345';

export const DEFAULT_INPUT: RunInput = {
  value: '',
  uf: '',
  asOf: '',
  year: '2026',
  n: '1',
  endDate: '',
  obfuscate: false,
  formatted: true,
  mode: 'permissive',
  fourteen: 'quatorze',
  pixKey: '123e4567-e12b-12d1-a456-426655440000',
  merchantName: 'Fulano de Tal',
  merchantCity: 'BRASILIA',
  amount: '',
  txid: '***',
  description: '',
};

const CHIP_LABELS: Record<Locale, Record<string, string>> = {
  'pt-BR': {
    masked: 'Ofuscado / Mascarado',
    pixStatic: 'Pix estático',
    invalidCrc: 'CRC inválido',
    staticKey: 'Chave estática',
    boleto47: 'Boleto 47 dígitos',
    badDv: 'DV inválido',
    boletoDate: '47 dígitos (2025-02-22)',
  },
  en: {
    masked: 'Obfuscated / Masked',
    pixStatic: 'Static Pix',
    invalidCrc: 'Invalid CRC',
    staticKey: 'Static key',
    boleto47: '47-digit bancário',
    badDv: 'Bad check digit',
    boletoDate: '47-digit (2025-02-22)',
  },
  es: {
    masked: 'Ofuscado / Enmascarado',
    pixStatic: 'Pix estático',
    invalidCrc: 'CRC inválido',
    staticKey: 'Clave estática',
    boleto47: 'Boleto 47 dígitos',
    badDv: 'DV inválido',
    boletoDate: '47 dígitos (2025-02-22)',
  },
};

/** The presets of each area, one file per area in ./presets (split by scripts/split_areas.py). */
const AREAS = import.meta.glob<(c: Record<string, string>) => Record<string, PresetChip[]>>(
  './presets/*.ts',
  { eager: true, import: 'default' },
);

export function getPresets(domain: string, op: string, locale: Locale = 'pt-BR'): PresetChip[] {
  const c = CHIP_LABELS[locale];
  const table: Record<string, PresetChip[]> = Object.assign(
    {},
    ...Object.values(AREAS).map((area) => area(c)),
  );
  return table[`${domain}.${op}`] ?? [];
}

export function getInitialInput(domain: string, op: string, locale: Locale = 'pt-BR'): RunInput {
  const first = getPresets(domain, op, locale)[0];
  return first ? { ...DEFAULT_INPUT, ...first.patch } : { ...DEFAULT_INPUT };
}
