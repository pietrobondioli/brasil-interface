import catalogRaw from '../data/generated/catalog.json';
import cliMcpRaw from '../data/generated/cli-mcp.json';
import statsRaw from '../data/generated/stats.json';

export type Locale = 'pt-BR' | 'en' | 'es';

export interface LocalizedText {
  'pt-BR': string;
  en: string;
}

export interface TriText {
  'pt-BR': string;
  en: string;
  es: string;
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
  description: TriText;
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

export interface CliCommandData {
  id: string;
  domain: string;
  op: string;
  slug: string;
  cliDomain: string;
  cliOp: string;
  usage: string;
  summary: LocalizedText;
  package: 'core' | 'apis';
  kind: string;
  mcpTool: string;
  params: { name: string; type: string }[];
  options: {
    name: string;
    flag: string;
    type: string;
    default: unknown;
    choices: string[];
    mcpAllowed: boolean;
  }[];
}

export interface McpToolData {
  name: string;
  description: string;
  idempotent: boolean;
  openWorld: boolean;
  requiresNetwork: boolean;
  strippedOptions: string[];
  functions: { id: string; domain: string; op: string; slug: string }[];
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
export const cliMcp = cliMcpRaw as { commands: CliCommandData[]; mcpTools: McpToolData[] };

const DOMAIN_TITLE_ES: Record<string, string> = {
  bank: 'Bancos (código y ISPB)',
  bcbFocus: 'BCB Focus (expectativas de mercado)',
  bcbPtax: 'BCB PTAX (tipo de cambio)',
  bcbSgs: 'BCB SGS (series temporales del Banco Central)',
  boleto: 'Boleto',
  brasilApi: 'BrasilAPI',
  caepf: 'CAEPF',
  cei: 'CEI',
  cep: 'CEP',
  cid10: 'CID-10',
  cest: 'CEST (especificador de sustitución tributaria)',
  cfop: 'CFOP (código fiscal de operaciones)',
  cno: 'CNO',
  cnh: 'CNH (licencia de conducir)',
  cnae: 'CNAE (clasificación nacional de actividades económicas)',
  cns: 'CNS (Cartão Nacional de Saúde)',
  cnpj: 'CNPJ',
  cpf: 'CPF',
  csosn: 'CSOSN (Simples Nacional)',
  cst: 'CST del ICMS',
  currency: 'Moneda',
  date: 'Fechas y feriados',
  email: 'Correo electrónico',
  ibge: 'IBGE (localidades y CNAE)',
  ie: 'Inscripción estatal (SP)',
  iban: 'IBAN',
  nfeKey: 'Clave de acceso NF-e',
  nfseKey: 'Clave de acceso NFS-e',
  rg: 'RG (registro general)',
  licensePlate: 'Placa de vehículo',
  municipality: 'Municipio',
  pis: 'PIS/PASEP',
  pixCode: 'Código BR de Pix',
  renavam: 'RENAVAM',
  voterId: 'Título electoral',
};

export function domainTitle(domain: DomainData, locale: Locale): string {
  if (locale === 'es') return DOMAIN_TITLE_ES[domain.id] ?? domain.title['pt-BR'];
  return domain.title[locale];
}

export function specText(text: LocalizedText, locale: Locale): string {
  return locale === 'en' ? text.en : text['pt-BR'];
}

export function getDomain(domainId: string): DomainData {
  const found = catalog.find((d) => d.id === domainId);
  if (!found) {
    throw new Error(`Unknown domain in catalog.json: ${domainId}`);
  }
  return found;
}

export function getFunction(domainId: string, op: string): { domain: DomainData; fn: FunctionData } {
  // A split domain (DEC-3) has one entry per package with the same id: take the entry that has the function.
  const domain = catalog.find((d) => d.id === domainId && d.functions.some((f) => f.op === op));
  const fn = domain?.functions.find((f) => f.op === op);
  if (!domain || !fn) {
    throw new Error(`Unknown function in catalog.json: ${domainId}.${op}`);
  }
  return { domain, fn };
}

export function homeHref(locale: Locale): string {
  if (locale === 'en') return '/en/';
  if (locale === 'es') return '/es/';
  return '/';
}

export function playgroundHref(locale: Locale): string {
  if (locale === 'en') return '/en/playground/';
  if (locale === 'es') return '/es/playground/';
  return '/playground/';
}

export function fnHref(locale: Locale, slug: string): string {
  if (locale === 'en') return `/en/functions/${slug}/`;
  if (locale === 'es') return `/es/funciones/${slug}/`;
  return `/funcoes/${slug}/`;
}

export function cliGuideHref(locale: Locale): string {
  if (locale === 'en') return '/en/cli/';
  if (locale === 'es') return '/es/cli/';
  return '/cli/';
}

export function cliRefHref(locale: Locale): string {
  if (locale === 'en') return '/en/cli/reference/';
  if (locale === 'es') return '/es/cli/referencia/';
  return '/cli/referencia/';
}

export function mcpGuideHref(locale: Locale): string {
  if (locale === 'en') return '/en/mcp/';
  if (locale === 'es') return '/es/mcp/';
  return '/mcp/';
}

export function mcpRefHref(locale: Locale): string {
  if (locale === 'en') return '/en/mcp/tools/';
  if (locale === 'es') return '/es/mcp/herramientas/';
  return '/mcp/ferramentas/';
}

// A split domain (DEC-3) has one entry per package with the same id; `package` picks the entry a category lists.
export const CATEGORY_GROUPS: {
  id: string;
  label: TriText;
  package: 'core' | 'apis';
  domains: string[];
}[] = [
  {
    id: 'documents',
    label: { 'pt-BR': 'Documentos', en: 'Documents', es: 'Documentos' },
    package: 'core',
    domains: ['cpf', 'cnpj', 'pis', 'cnh', 'voterId', 'renavam', 'ie', 'licensePlate', 'caepf', 'cei', 'cno', 'rg', 'cns', 'nfeKey', 'nfseKey', 'cfop', 'cest', 'cst', 'csosn'],
  },
  {
    id: 'payments',
    label: { 'pt-BR': 'Pagamentos', en: 'Payments', es: 'Pagos' },
    package: 'core',
    domains: ['pixCode', 'boleto', 'iban', 'bank'],
  },
  {
    id: 'data',
    label: { 'pt-BR': 'Dados e Formatação', en: 'Data & Formatting', es: 'Datos y Formato' },
    package: 'core',
    domains: ['currency', 'date', 'municipality', 'cep', 'email', 'cid10', 'cnae'],
  },
  {
    id: 'apis',
    label: { 'pt-BR': 'APIs Públicas (rede)', en: 'Public APIs (network)', es: 'APIs Públicas (red)' },
    package: 'apis',
    domains: ['ibge', 'bcbFocus', 'bcbPtax', 'bcbSgs', 'brasilApi', 'cep'],
  },
];
