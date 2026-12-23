import * as boleto from '@brasil-interface/core/boleto';
import * as cnh from '@brasil-interface/core/cnh';
import * as cnpj from '@brasil-interface/core/cnpj';
import * as cpf from '@brasil-interface/core/cpf';
import * as currency from '@brasil-interface/core/currency';
import * as date from '@brasil-interface/core/date';
import * as ie from '@brasil-interface/core/ie';
import * as legalProcess from '@brasil-interface/core/legal-process';
import * as phone from '@brasil-interface/core/phone';
import * as pis from '@brasil-interface/core/pis';
import * as pixCode from '@brasil-interface/core/pix-code';
import * as renavam from '@brasil-interface/core/renavam';
import * as voterId from '@brasil-interface/core/voter-id';
import {
  BrasilInterfaceError,
  bank,
  caepf,
  cei,
  cep,
  cest,
  cfop,
  cno,
  cns,
  cst,
  csosn,
  email,
  iban,
  licensePlate,
  nfeKey,
  nfseKey,
  rg,
  state,
} from '@brasil-interface/core';

export interface RunInput {
  value: string;
  uf: string;
  asOf: string;
  year: string;
  n: string;
  endDate: string;
  obfuscate: boolean;
  formatted: boolean;
  mode: 'permissive' | 'strict';
  fourteen: 'quatorze' | 'catorze';
  pixKey: string;
  merchantName: string;
  merchantCity: string;
  amount: string;
  txid: string;
  description: string;
}

export type RunResult =
  | { ok: true; value: unknown }
  | { ok: false; kind: string; message: string };

export const OFFLINE_DOMAINS = new Set([
  'cpf',
  'cnpj',
  'pis',
  'cnh',
  'voterId',
  'renavam',
  'ie',
  'municipality',
  'currency',
  'date',
  'pixCode',
  'boleto',
  'cep',
  'email',
  'licensePlate',
  'phone',
  'legalProcess',
  'caepf',
  'cei',
  'cno',
  'rg',
  'cns',
  'cid10',
  'iban',
  'bank',
  'nfeKey',
  'nfseKey',
  'cfop',
  'cest',
  'cst',
  'csosn',
  'state',
]);

/** A playground runner per function id. Each area added after the split has its own file in ./runners. */
export type AreaRunners = Record<string, (i: RunInput) => unknown>;
const AREAS = import.meta.glob<{ default: AreaRunners; noInput?: readonly string[] }>('./runners/*.ts', {
  eager: true,
});
const AREA_RUNNERS: AreaRunners = Object.assign({}, ...Object.values(AREAS).map((area) => area.default));
/** The function ids that take no input, as each area file declares them. */
export const NO_INPUT = new Set(Object.values(AREAS).flatMap((area) => area.noInput ?? []));
for (const id of Object.keys(AREA_RUNNERS)) {
  OFFLINE_DOMAINS.add(id.slice(0, id.indexOf('.')));
}


// An empty count is not a number, so the core reports it as invalid_argument instead of as 0.
function dayCount(text: string): number {
  return text.trim() === '' ? Number.NaN : Number(text);
}

async function runCore(domain: string, op: string, i: RunInput): Promise<unknown> {
  const key = `${domain}.${op}`;
  const area = AREA_RUNNERS[key];
  if (area) {
    return await area(i);
  }
  switch (key) {
    case 'cpf.isValid':
      return cpf.isValid(i.value);
    case 'cpf.format':
      return cpf.format(i.value, { obfuscate: i.obfuscate });
    case 'cpf.parse':
      return cpf.parse(i.value);
    case 'cpf.generate':
      return cpf.generate({ formatted: i.formatted });
    case 'cpf.getInfo':
      return cpf.getInfo(i.value);
    case 'cnpj.isValid':
      return cnpj.isValid(i.value);
    case 'cnpj.format':
      return cnpj.format(i.value);
    case 'cnpj.parse':
      return cnpj.parse(i.value);
    case 'cnpj.generate':
      return cnpj.generate({ formatted: i.formatted });
    case 'cnpj.getInfo':
      return cnpj.getInfo(i.value);
    case 'phone.isValid':
      return phone.isValid(i.value);
    case 'phone.format':
      return phone.format(i.value);
    case 'phone.generate':
      return phone.generate({ formatted: i.formatted });
    case 'phone.removeInternationalDialingCode':
      return phone.removeInternationalDialingCode(i.value);
    case 'legalProcess.isValid':
      return legalProcess.isValid(i.value);
    case 'legalProcess.format':
      return legalProcess.format(i.value);
    case 'legalProcess.generate':
      return legalProcess.generate({ formatted: i.formatted });
    case 'legalProcess.parse':
      return legalProcess.parse(i.value);
    case 'legalProcess.getInfo':
      return legalProcess.getInfo(i.value);
    case 'pis.isValid':
      return pis.isValid(i.value);
    case 'pis.format':
      return pis.format(i.value);
    case 'pis.parse':
      return pis.parse(i.value);
    case 'pis.generate':
      return pis.generate({ formatted: i.formatted });
    case 'cnh.isValid':
      return cnh.isValid(i.value);
    case 'cnh.parse':
      return cnh.parse(i.value);
    case 'cnh.generate':
      return cnh.generate();
    case 'voterId.isValid':
      return voterId.isValid(i.value, { mode: i.mode });
    case 'voterId.parse':
      return voterId.parse(i.value);
    case 'voterId.generate':
      return voterId.generate();
    case 'voterId.getInfo':
      return voterId.getInfo(i.value);
    case 'renavam.isValid':
      return renavam.isValid(i.value);
    case 'renavam.generate':
      return renavam.generate();
    case 'ie.isValid':
      return ie.isValid(i.value, i.uf.trim().toUpperCase(), { mode: i.mode });
    case 'ie.format':
      return ie.format(i.value, i.uf.trim().toUpperCase());
    case 'ie.parse':
      return ie.parse(i.value, i.uf.trim().toUpperCase());
    case 'ie.generate':
      return ie.generate({ uf: i.uf.trim().toUpperCase(), formatted: i.formatted });
    case 'currency.format':
      return currency.format(i.value);
    case 'currency.convertToWords':
      return currency.convertToWords(i.value, { fourteen: i.fourteen });
    case 'currency.parse':
      return currency.parse(i.value);
    case 'date.convertToWords':
      return date.convertToWords(i.value);
    case 'date.isHoliday':
      return date.isHoliday(i.value, i.uf.trim() ? { uf: i.uf.trim().toUpperCase() } : undefined);
    case 'date.getHolidays': {
      const parsedYear = Number.parseInt(i.year.trim(), 10);
      return date.getHolidays(parsedYear, i.uf.trim() ? { uf: i.uf.trim().toUpperCase() } : undefined);
    }
    case 'date.isBusinessDay':
      return date.isBusinessDay(i.value, i.uf.trim() ? { uf: i.uf.trim().toUpperCase() } : undefined);
    case 'date.addBusinessDays':
      return date.addBusinessDays(i.value, dayCount(i.n), i.uf.trim() ? { uf: i.uf.trim().toUpperCase() } : undefined);
    case 'date.subBusinessDays':
      return date.subBusinessDays(i.value, dayCount(i.n), i.uf.trim() ? { uf: i.uf.trim().toUpperCase() } : undefined);
    case 'date.differenceInBusinessDays':
      return date.differenceInBusinessDays(
        i.value,
        i.endDate,
        i.uf.trim() ? { uf: i.uf.trim().toUpperCase() } : undefined,
      );
    case 'pixCode.isValid':
      return pixCode.isValid(i.value);
    case 'pixCode.getInfo':
      return pixCode.getInfo(i.value);
    case 'pixCode.build':
      return pixCode.build({
        pixKey: i.pixKey,
        merchantName: i.merchantName,
        merchantCity: i.merchantCity,
        amount: i.amount.trim() ? i.amount.trim() : null,
        txid: i.txid.trim() ? i.txid.trim() : null,
        description: i.description.trim() ? i.description.trim() : null,
      });
    case 'boleto.isValid':
      return boleto.isValid(i.value);
    case 'boleto.parse':
      return boleto.parse(i.value);
    case 'boleto.getInfo':
      return boleto.getInfo(i.value, i.asOf.trim() ? { asOf: i.asOf.trim() } : undefined);
    case 'caepf.isValid':
      return caepf.isValid(i.value);
    case 'caepf.format':
      return caepf.format(i.value);
    case 'caepf.parse':
      return caepf.parse(i.value);
    case 'cei.isValid':
      return cei.isValid(i.value);
    case 'cei.format':
      return cei.format(i.value);
    case 'cei.parse':
      return cei.parse(i.value);
    case 'cno.isValid':
      return cno.isValid(i.value);
    case 'cno.format':
      return cno.format(i.value);
    case 'cno.parse':
      return cno.parse(i.value);
    case 'rg.isValid':
      return rg.isValid(i.value, i.uf.trim().toUpperCase());
    case 'rg.format':
      return rg.format(i.value, i.uf.trim().toUpperCase());
    case 'rg.parse':
      return rg.parse(i.value, i.uf.trim().toUpperCase());
    case 'rg.generate':
      return i.uf.trim()
        ? rg.generate({ uf: i.uf.trim().toUpperCase(), formatted: i.formatted })
        : rg.generate({ formatted: i.formatted });
    case 'cns.isValid':
      return cns.isValid(i.value);
    case 'cns.format':
      return cns.format(i.value);
    case 'cns.parse':
      return cns.parse(i.value);
    case 'cid10.isValid': {
      const cid10 = await import('@brasil-interface/core/cid10');
      return cid10.isValid(i.value);
    }
    case 'cid10.format': {
      const cid10 = await import('@brasil-interface/core/cid10');
      return cid10.format(i.value);
    }
    case 'cid10.parse': {
      const cid10 = await import('@brasil-interface/core/cid10');
      return cid10.parse(i.value);
    }
    case 'cid10.get': {
      const cid10 = await import('@brasil-interface/core/cid10');
      return cid10.get(i.value);
    }
    case 'iban.isValid':
      return iban.isValid(i.value);
    case 'iban.format':
      return iban.format(i.value);
    case 'iban.parse':
      return iban.parse(i.value);
    case 'iban.getInfo':
      return iban.getInfo(i.value);
    case 'bank.getByCode':
      return bank.getByCode(i.value);
    case 'bank.getByIspb':
      return bank.getByIspb(i.value);
    case 'bank.list':
      return bank.list();
    case 'nfeKey.isValid':
      return nfeKey.isValid(i.value);
    case 'nfeKey.format':
      return nfeKey.format(i.value);
    case 'nfeKey.parse':
      return nfeKey.parse(i.value);
    case 'nfeKey.getInfo':
      return nfeKey.getInfo(i.value);
    case 'nfseKey.isValid':
      return nfseKey.isValid(i.value);
    case 'nfseKey.parse':
      return nfseKey.parse(i.value);
    case 'nfseKey.getInfo':
      return nfseKey.getInfo(i.value);
    case 'cfop.isValid':
      return cfop.isValid(i.value);
    case 'cfop.format':
      return cfop.format(i.value);
    case 'cfop.parse':
      return cfop.parse(i.value);
    case 'cfop.get':
      return cfop.get(i.value);
    case 'cest.format':
      return cest.format(i.value);
    case 'cest.parse':
      return cest.parse(i.value);
    case 'cst.isValid':
      return cst.isValid(i.value);
    case 'csosn.isValid':
      return csosn.isValid(i.value);
    case 'cep.isValid':
      return cep.isValid(i.value);
    case 'cep.format':
      return cep.format(i.value);
    case 'cep.generate':
      return cep.generate({ formatted: i.formatted });
    case 'cep.parse':
      return cep.parse(i.value);
    case 'cep.getState':
      return cep.getState(i.value);
    case 'email.isValid':
      return email.isValid(i.value);
    case 'licensePlate.isValid':
      return licensePlate.isValid(i.value);
    case 'licensePlate.format':
      return licensePlate.format(i.value);
    case 'licensePlate.generate':
      return licensePlate.generate({ formatted: i.formatted });
    case 'licensePlate.getFormat':
      return licensePlate.getFormat(i.value);
    case 'licensePlate.convertToMercosul':
      return licensePlate.convertToMercosul(i.value);
    case 'state.getByIbgeCode':
      return state.getByIbgeCode(i.value);
    case 'state.getNameByCode':
      return state.getNameByCode(i.value);
    case 'state.getCodeByName':
      return state.getCodeByName(i.value);
    case 'state.getTimezone':
      return state.getTimezone(i.value);
    case 'state.list':
      return state.list();
    case 'state.listByRegion':
      return state.listByRegion(i.value);
    case 'state.getRegions':
      return state.getRegions();
    default:
      throw new Error(`Unsupported offline operation: ${key}`);
  }
}

export async function executeOffline(domain: string, op: string, input: RunInput): Promise<RunResult> {
  try {
    const value = await runCore(domain, op, input);
    return { ok: true, value };
  } catch (err) {
    if (err instanceof BrasilInterfaceError) {
      return { ok: false, kind: err.kind, message: err.message };
    }
    return {
      ok: false,
      kind: 'error',
      message: err instanceof Error ? err.message : String(err),
    };
  }
}
