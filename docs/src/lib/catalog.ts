import catalogRaw from '../data/generated/catalog.json';
import statsRaw from '../data/generated/stats.json';

export type Locale = 'pt-BR' | 'en';

export interface LocalizedText {
  'pt-BR': string;
  en: string;
}

export interface Snippet {
  lang: string;
  label: string;
  codeLang: string;
  code: string;
}

export interface SignatureRow {
  lang: string;
  label: string;
  signature: string;
}

export interface SourceRef {
  id: string;
  title: string;
  tier: number | null;
  status: string | null;
}

export interface RuleSourceRef {
  id: string;
  locator: string;
  status: string;
  title: string;
  tier: number | null;
}

export interface RuleEntry {
  id: string;
  anchor: string;
  text: LocalizedText;
  provenance: string;
  sources: RuleSourceRef[];
}

export interface OptionEntry {
  name: string;
  type: string;
  default: unknown;
  rule: string | null;
}

export interface ErrorEntry {
  kind: string;
  description: LocalizedText;
}

export interface ExampleRow {
  args: string[];
  options: string | null;
  result: string;
  isError: boolean;
  sourceKind: string;
  curated: boolean;
}

export interface FunctionData {
  id: string;
  domain: string;
  op: string;
  slug: string;
  kind: string;
  package: 'core' | 'apis';
  provenance: string;
  mcpTool: string;
  canFail: boolean;
  summary: LocalizedText;
  returns: string;
  params: { name: string; type: string }[];
  options: OptionEntry[];
  errors: ErrorEntry[];
  provenanceSources: SourceRef[];
  rules: RuleEntry[];
  signatures: SignatureRow[];
  snippets: Snippet[];
  examples: ExampleRow[];
}

export interface DomainData {
  id: string;
  package: 'core' | 'apis';
  title: LocalizedText;
  summary: LocalizedText;
  proofFile: string | null;
  proofUrl: string | null;
  behaviourUrl: string;
  casesUrl: string;
  functions: FunctionData[];
}

export interface StatsData {
  languages: number;
  domains: number;
  totalSpecDomains: number;
  pendingDomains: number;
  functions: number;
  coreFunctions: number;
  apisFunctions: number;
  cases: number;
  sourcesTotal: number;
  sourcesTier1: number;
  sourcesTier2: number;
  sourcesRead: number;
  evidenceFiles: number;
  leanFiles: number;
  leanDomains: number;
  coreRuntimeDeps: number;
}

export const catalog = catalogRaw.domains as DomainData[];
export const stats = statsRaw as StatsData;

export function getDomain(domainId: string): DomainData {
  const found = catalog.find((d) => d.id === domainId);
  if (!found) {
    throw new Error(`Unknown domain in catalog.json: ${domainId}`);
  }
  return found;
}

export function getFunction(domainId: string, op: string): { domain: DomainData; fn: FunctionData } {
  const domain = getDomain(domainId);
  const fn = domain.functions.find((f) => f.op === op);
  if (!fn) {
    throw new Error(`Unknown function in catalog.json: ${domainId}.${op}`);
  }
  return { domain, fn };
}

export function fnHref(locale: Locale, slug: string): string {
  return locale === 'en' ? `/en/functions/${slug}/` : `/funcoes/${slug}/`;
}

export const CATEGORY_GROUPS: {
  id: string;
  label: LocalizedText;
  domains: string[];
}[] = [
  {
    id: 'documents',
    label: { 'pt-BR': 'Documentos', en: 'Documents' },
    domains: ['cpf', 'cnpj', 'pis', 'cnh', 'voterId', 'renavam', 'ie'],
  },
  {
    id: 'payments',
    label: { 'pt-BR': 'Pagamentos', en: 'Payments' },
    domains: ['pixCode', 'boleto'],
  },
  {
    id: 'data',
    label: { 'pt-BR': 'Dados e Formatação', en: 'Data & Formatting' },
    domains: ['currency', 'date', 'municipality'],
  },
  {
    id: 'apis',
    label: { 'pt-BR': 'APIs Públicas (rede)', en: 'Public APIs (network)' },
    domains: ['ibge', 'bcbSgs'],
  },
];
