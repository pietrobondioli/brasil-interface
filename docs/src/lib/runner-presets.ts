import type { RunInput } from './runner';

export interface PresetChip {
  label: string;
  patch: Partial<RunInput>;
}

const PIX_STATIC =
  '00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-4266554400005204000053039865802BR5913Fulano de Tal6008BRASILIA62070503***63041D3D';

const BOLETO_47 = '00190000090123456789701234567897610000000012345';

export const DEFAULT_INPUT: RunInput = {
  value: '',
  uf: '',
  asOf: '',
  year: '2026',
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

const PRESETS: Record<string, PresetChip[]> = {
  'cpf.isValid': [
    { label: '529.982.247-25', patch: { value: '529.982.247-25' } },
    { label: '52998224726', patch: { value: '52998224726' } },
    { label: '11111111111', patch: { value: '11111111111' } },
  ],
  'cpf.format': [
    { label: '52998224725', patch: { value: '52998224725', obfuscate: false } },
    { label: 'Ofuscado / Masked', patch: { value: '52998224725', obfuscate: true } },
  ],
  'cpf.parse': [
    { label: '529.982.247-25', patch: { value: '529.982.247-25' } },
    { label: '123', patch: { value: '123' } },
  ],
  'cpf.getInfo': [
    { label: '529.982.247-25', patch: { value: '529.982.247-25' } },
    { label: '12345678900', patch: { value: '12345678900' } },
  ],
  'cnpj.isValid': [
    { label: '12.ABC.345/01DE-35', patch: { value: '12.ABC.345/01DE-35' } },
    { label: '12.ABC.345/01DE-36', patch: { value: '12.ABC.345/01DE-36' } },
  ],
  'cnpj.format': [{ label: '12ABC34501DE35', patch: { value: '12ABC34501DE35' } }],
  'cnpj.parse': [{ label: '12.abc.345/01de-35', patch: { value: '12.abc.345/01de-35' } }],
  'pis.isValid': [
    { label: '120.5641.284-7', patch: { value: '120.5641.284-7' } },
    { label: '120.5641.284-8', patch: { value: '120.5641.284-8' } },
  ],
  'pis.format': [{ label: '12056412847', patch: { value: '12056412847' } }],
  'pis.parse': [{ label: '120.5641.284-7', patch: { value: '120.5641.284-7' } }],
  'cnh.isValid': [
    { label: '89389831351', patch: { value: '89389831351' } },
    { label: '12345678900', patch: { value: '12345678900' } },
  ],
  'cnh.parse': [{ label: '893 898 313 51', patch: { value: '893 898 313 51' } }],
  'voterId.isValid': [
    { label: '000000000191', patch: { value: '000000000191', mode: 'permissive' } },
    { label: '123456789012', patch: { value: '123456789012', mode: 'permissive' } },
  ],
  'voterId.parse': [{ label: '0000 0000 0191', patch: { value: '0000 0000 0191' } }],
  'voterId.getInfo': [{ label: '000000000191', patch: { value: '000000000191' } }],
  'renavam.isValid': [
    { label: '00639884962', patch: { value: '00639884962' } },
    { label: '00639884963', patch: { value: '00639884963' } },
  ],
  'ie.isValid': [
    { label: '110.042.490.114 (SP)', patch: { value: '110.042.490.114', uf: 'SP', mode: 'permissive' } },
    { label: '110.042.490.115 (SP)', patch: { value: '110.042.490.115', uf: 'SP', mode: 'permissive' } },
  ],
  'ie.format': [{ label: '110042490114 (SP)', patch: { value: '110042490114', uf: 'SP' } }],
  'ie.parse': [{ label: '110.042.490.114 (SP)', patch: { value: '110.042.490.114', uf: 'SP' } }],
  'municipality.getByCode': [
    { label: '3550308 (São Paulo)', patch: { value: '3550308' } },
    { label: '1400100 (Boa Vista)', patch: { value: '1400100' } },
  ],
  'municipality.getCodeByName': [
    { label: 'São Paulo / SP', patch: { value: 'São Paulo', uf: 'SP' } },
    { label: 'Boa Vista / RR', patch: { value: 'Boa Vista', uf: 'RR' } },
  ],
  'currency.format': [
    { label: '1234.56', patch: { value: '1234.56' } },
    { label: '0.99', patch: { value: '0.99' } },
    { label: '1234,56', patch: { value: '1234,56' } },
  ],
  'currency.convertToWords': [
    { label: '1234.56', patch: { value: '1234.56', fourteen: 'quatorze' } },
    { label: '14.00 (catorze)', patch: { value: '14.00', fourteen: 'catorze' } },
  ],
  'date.isHoliday': [
    { label: '2026-07-09 (SP)', patch: { value: '2026-07-09', uf: 'SP' } },
    { label: '2026-07-09 (BR)', patch: { value: '2026-07-09', uf: '' } },
    { label: '2026-12-25 (BR)', patch: { value: '2026-12-25', uf: '' } },
  ],
  'date.getHolidays': [
    { label: '2026 (SP)', patch: { year: '2026', uf: 'SP' } },
    { label: '2026 (BR)', patch: { year: '2026', uf: '' } },
  ],
  'pixCode.isValid': [
    { label: 'Static Pix', patch: { value: PIX_STATIC } },
    { label: 'Invalid CRC', patch: { value: `${PIX_STATIC.slice(0, -1)}0` } },
  ],
  'pixCode.getInfo': [{ label: 'Static Pix', patch: { value: PIX_STATIC } }],
  'pixCode.build': [
    {
      label: 'Static key',
      patch: {
        pixKey: '123e4567-e12b-12d1-a456-426655440000',
        merchantName: 'Fulano de Tal',
        merchantCity: 'BRASILIA',
        amount: '',
        txid: '***',
        description: '',
      },
    },
  ],
  'boleto.isValid': [
    { label: '47-digit bancário', patch: { value: BOLETO_47 } },
    { label: 'Bad check digit', patch: { value: `${BOLETO_47.slice(0, -1)}9` } },
  ],
  'boleto.parse': [{ label: '47-digit bancário', patch: { value: BOLETO_47 } }],
  'boleto.getInfo': [{ label: '47-digit (2025-02-22)', patch: { value: BOLETO_47, asOf: '2025-02-22' } }],
};

export function getPresets(domain: string, op: string): PresetChip[] {
  return PRESETS[`${domain}.${op}`] ?? [];
}

export function getInitialInput(domain: string, op: string): RunInput {
  const first = getPresets(domain, op)[0];
  return first ? { ...DEFAULT_INPUT, ...first.patch } : { ...DEFAULT_INPUT };
}
