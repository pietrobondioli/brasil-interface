import type { Locale } from './catalog';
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

export function getPresets(domain: string, op: string, locale: Locale = 'pt-BR'): PresetChip[] {
  const c = CHIP_LABELS[locale];
  const table: Record<string, PresetChip[]> = {
    'cpf.isValid': [
      { label: '529.982.247-25', patch: { value: '529.982.247-25' } },
      { label: '52998224726', patch: { value: '52998224726' } },
      { label: '11111111111', patch: { value: '11111111111' } },
    ],
    'cpf.format': [
      { label: '52998224725', patch: { value: '52998224725', obfuscate: false } },
      { label: c.masked ?? 'Masked', patch: { value: '52998224725', obfuscate: true } },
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
    'phone.isValid': [
      { label: '(11) 99999-9999', patch: { value: '(11) 99999-9999' } },
      { label: '11 3333-3333', patch: { value: '11 3333-3333' } },
    ],
    'phone.format': [{ label: '1133333333', patch: { value: '1133333333' } }],
    'phone.removeInternationalDialingCode': [
      { label: '+55 11 99999-9999', patch: { value: '+55 11 99999-9999' } },
    ],
    'legalProcess.isValid': [
      { label: '0122386-69.2025.1.00.0000', patch: { value: '0122386-69.2025.1.00.0000' } },
      { label: '0122386-00.2025.1.00.0000', patch: { value: '0122386-00.2025.1.00.0000' } },
    ],
    'legalProcess.format': [{ label: '01223866920251000000', patch: { value: '01223866920251000000' } }],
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
      { label: c.pixStatic ?? 'Static Pix', patch: { value: PIX_STATIC } },
      { label: c.invalidCrc ?? 'Invalid CRC', patch: { value: `${PIX_STATIC.slice(0, -1)}0` } },
    ],
    'pixCode.getInfo': [{ label: c.pixStatic ?? 'Static Pix', patch: { value: PIX_STATIC } }],
    'pixCode.build': [
      {
        label: c.staticKey ?? 'Static key',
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
      { label: c.boleto47 ?? 'Boleto 47', patch: { value: BOLETO_47 } },
      { label: c.badDv ?? 'Bad DV', patch: { value: `${BOLETO_47.slice(0, -1)}9` } },
    ],
    'boleto.parse': [{ label: c.boleto47 ?? 'Boleto 47', patch: { value: BOLETO_47 } }],
    'boleto.getInfo': [{ label: c.boletoDate ?? 'Boleto 47', patch: { value: BOLETO_47, asOf: '2025-02-22' } }],
    'cns.isValid': [
      { label: '898001161218361', patch: { value: '898001161218361' } },
      { label: '900012345678906', patch: { value: '900012345678906' } },
    ],
    'cns.format': [{ label: '898001161218361', patch: { value: '898001161218361' } }],
    'cns.parse': [{ label: '898001161218361', patch: { value: '898001161218361' } }],
    'cid10.isValid': [
      { label: 'A00.0', patch: { value: 'A00.0' } },
      { label: 'A000', patch: { value: 'A000' } },
    ],
    'cid10.format': [{ label: 'A000', patch: { value: 'A000' } }],
    'cid10.parse': [{ label: 'A00.0', patch: { value: 'A00.0' } }],
    'cid10.get': [{ label: 'A00.0', patch: { value: 'A00.0' } }],
    'gtin.isValid': [
      { label: '73513537', patch: { value: '73513537' } },
      { label: '6291041500214', patch: { value: '6291041500214' } },
    ],
    'gtin.getInfo': [{ label: '6291041500213', patch: { value: '6291041500213' } }],
    'iban.isValid': [
      { label: 'BR18 0036 0305 0000 1000 9795 493C 1', patch: { value: 'BR18 0036 0305 0000 1000 9795 493C 1' } },
      { label: 'BR1800360305000010009795493C1', patch: { value: 'BR1800360305000010009795493C1' } },
    ],
    'iban.format': [{ label: 'BR1800360305000010009795493C1', patch: { value: 'BR1800360305000010009795493C1' } }],
    'iban.parse': [{ label: 'BR1800360305000010009795493C1', patch: { value: 'BR1800360305000010009795493C1' } }],
    'iban.getInfo': [{ label: 'BR1800360305000010009795493C1', patch: { value: 'BR1800360305000010009795493C1' } }],
    'isbn.isValid': [
      { label: '978-92-95055-12-4', patch: { value: '978-92-95055-12-4' } },
      { label: '9780306406158', patch: { value: '9780306406158' } },
    ],
    'isbn.format': [{ label: '978-92-95055-12-4', patch: { value: '978-92-95055-12-4' } }],
    'isbn.parse': [{ label: '978 92 95055 12 4', patch: { value: '978 92 95055 12 4' } }],
    'isbn.getInfo': [{ label: '9780306406157', patch: { value: '9780306406157' } }],
    'bank.getByCode': [
      { label: '001', patch: { value: '001' } },
      { label: '341', patch: { value: '341' } },
    ],
    'bank.getByIspb': [
      { label: '00000000', patch: { value: '00000000' } },
      { label: '60701190', patch: { value: '60701190' } },
    ],
    'caepf.isValid': [
      { label: '123.456.789/001-00', patch: { value: '123.456.789/001-00' } },
      { label: '123.456.789/001-01', patch: { value: '123.456.789/001-01' } },
    ],
    'caepf.format': [{ label: '12345678900100', patch: { value: '12345678900100' } }],
    'caepf.parse': [{ label: '123.456.789/001-00', patch: { value: '123.456.789/001-00' } }],
    'cei.isValid': [
      { label: '21.234.56789/16', patch: { value: '21.234.56789/16' } },
      { label: '212345678917', patch: { value: '212345678917' } },
    ],
    'cei.format': [{ label: '212345678916', patch: { value: '212345678916' } }],
    'cei.parse': [{ label: '21.234.56789/16', patch: { value: '21.234.56789/16' } }],
    'cno.isValid': [
      { label: '21.234.56789/16', patch: { value: '21.234.56789/16' } },
      { label: '212345678917', patch: { value: '212345678917' } },
    ],
    'cno.format': [{ label: '212345678916', patch: { value: '212345678916' } }],
    'cno.parse': [{ label: '21.234.56789/16', patch: { value: '21.234.56789/16' } }],
    'rg.isValid': [
      { label: '12.030.001-1 (SP)', patch: { value: '12.030.001-1', uf: 'SP' } },
      { label: '2.799.811-1 (RJ)', patch: { value: '2.799.811-1', uf: 'RJ' } },
      { label: 'M27998111 (MG)', patch: { value: 'M27998111', uf: 'MG' } },
    ],
    'rg.format': [
      { label: '120300011 (SP)', patch: { value: '120300011', uf: 'SP' } },
      { label: '27998111 (MG)', patch: { value: '27998111', uf: 'MG' } },
    ],
    'rg.parse': [{ label: '12.030.001-1 (SP)', patch: { value: '12.030.001-1', uf: 'SP' } }],
    'nfeKey.isValid': [
      { label: '35260711222333000181550010000000011000000013', patch: { value: '35260711222333000181550010000000011000000013' } },
      { label: '35260711222333000181550010000000011000000014', patch: { value: '35260711222333000181550010000000011000000014' } },
    ],
    'nfeKey.format': [{ label: '35260711222333000181550010000000011000000013', patch: { value: '35260711222333000181550010000000011000000013' } }],
    'nfeKey.parse': [{ label: '3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013', patch: { value: '3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013' } }],
    'nfeKey.getInfo': [{ label: '35260711222333000181550010000000011000000013', patch: { value: '35260711222333000181550010000000011000000013' } }],
    'nfseKey.isValid': [
      { label: '35503082299999999000191000000000012326100000045674', patch: { value: '35503082299999999000191000000000012326100000045674' } },
      { label: '31062001251235800000112230000000173023019580208160', patch: { value: '31062001251235800000112230000000173023019580208160' } },
    ],
    'nfseKey.parse': [{ label: '35503082299999999000191000000000012326100000045674', patch: { value: '35503082299999999000191000000000012326100000045674' } }],
    'nfseKey.getInfo': [{ label: '35503082299999999000191000000000012326100000045674', patch: { value: '35503082299999999000191000000000012326100000045674' } }],
    'cfop.isValid': [
      { label: '5.102', patch: { value: '5.102' } },
      { label: '5.900', patch: { value: '5.900' } },
    ],
    'cfop.format': [{ label: '5102', patch: { value: '5102' } }],
    'cfop.parse': [{ label: '5.102', patch: { value: '5.102' } }],
    'cfop.get': [{ label: '1.101', patch: { value: '1.101' } }],
    'cest.format': [{ label: '0100100', patch: { value: '0100100' } }],
    'cest.parse': [{ label: '01.001.00', patch: { value: '01.001.00' } }],
    'cst.isValid': [
      { label: '102', patch: { value: '102' } },
      { label: '052', patch: { value: '052' } },
    ],
    'csosn.isValid': [
      { label: '101', patch: { value: '101' } },
      { label: '104', patch: { value: '104' } },
    ],
    'cep.isValid': [
      { label: '01310-100', patch: { value: '01310-100' } },
      { label: '1310100', patch: { value: '1310100' } },
    ],
    'cep.format': [{ label: '01310100', patch: { value: '01310100' } }],
    'email.isValid': [
      { label: 'contato@example.com', patch: { value: 'contato@example.com' } },
      { label: 'user@-example.com', patch: { value: 'user@-example.com' } },
    ],
    'licensePlate.isValid': [
      { label: 'ABC1D23', patch: { value: 'ABC1D23' } },
      { label: 'ABC-1234', patch: { value: 'ABC-1234' } },
      { label: 'AB1C234', patch: { value: 'AB1C234' } },
    ],
    'licensePlate.format': [
      { label: 'ABC1234', patch: { value: 'ABC1234' } },
      { label: 'ABC1D23', patch: { value: 'ABC1D23' } },
    ],
    'licensePlate.getFormat': [
      { label: 'ABC-1234', patch: { value: 'ABC-1234' } },
      { label: 'ABC1D23', patch: { value: 'ABC1D23' } },
    ],
    'licensePlate.convertToMercosul': [{ label: 'ABC-1234', patch: { value: 'ABC-1234' } }],
    'state.getByIbgeCode': [
      { label: '35 (São Paulo)', patch: { value: '35' } },
      { label: '53 (Distrito Federal)', patch: { value: '53' } },
      { label: '99', patch: { value: '99' } },
    ],
    'state.getNameByCode': [
      { label: '35 (São Paulo)', patch: { value: '35' } },
      { label: '11 (Rondônia)', patch: { value: '11' } },
    ],
    'state.getCodeByName': [
      { label: 'Pará', patch: { value: 'Pará' } },
      { label: 'sao  paulo', patch: { value: 'sao  paulo' } },
    ],
    'state.getTimezone': [
      { label: 'SP', patch: { value: 'SP' } },
      { label: 'AC', patch: { value: 'AC' } },
      { label: 'AM', patch: { value: 'AM' } },
    ],
    'state.listByRegion': [
      { label: 'SE', patch: { value: 'SE' } },
      { label: 'CO', patch: { value: 'CO' } },
      { label: 'XX', patch: { value: 'XX' } },
    ],
    'passport.isValid': [
      { label: 'CS265436', patch: { value: 'CS265436' } },
      { label: 'cs 265436', patch: { value: 'cs 265436' } },
      { label: 'C5265436', patch: { value: 'C5265436' } },
    ],
    'passport.format': [
      { label: 'cs 265436', patch: { value: 'cs 265436' } },
      { label: 'CS26543', patch: { value: 'CS26543' } },
    ],
    'passport.parse': [
      { label: 'AB 123456', patch: { value: 'AB 123456' } },
      { label: '1H123456', patch: { value: '1H123456' } },
    ],
    'creditCard.isValid': [
      { label: '4242424242424242', patch: { value: '4242424242424242' } },
      { label: '4242 4242 4242 4243', patch: { value: '4242 4242 4242 4243' } },
    ],
    'vin.isValid': [
      { label: '1M8GDM9AXKP042788', patch: { value: '1M8GDM9AXKP042788', mode: 'strict' } },
      { label: '1M8GDM9A0KP042788', patch: { value: '1M8GDM9A0KP042788', mode: 'permissive' } },
    ],
  };
  return table[`${domain}.${op}`] ?? [];
}

export function getInitialInput(domain: string, op: string, locale: Locale = 'pt-BR'): RunInput {
  const first = getPresets(domain, op, locale)[0];
  return first ? { ...DEFAULT_INPUT, ...first.patch } : { ...DEFAULT_INPUT };
}
