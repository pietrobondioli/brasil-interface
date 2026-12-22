function cyrb128(str) {
  let h1 = 1779033703, h2 = 3144134277, h3 = 1013904242, h4 = 2773480762;
  for (let i = 0; i < str.length; i++) {
    const k = str.charCodeAt(i);
    h1 = h2 ^ Math.imul(h1 ^ k, 597399067);
    h2 = h3 ^ Math.imul(h2 ^ k, 2869860233);
    h3 = h4 ^ Math.imul(h3 ^ k, 951274213);
    h4 = h1 ^ Math.imul(h4 ^ k, 2716044179);
  }
  h1 = Math.imul(h3 ^ (h1 >>> 18), 597399067);
  h2 = Math.imul(h4 ^ (h2 >>> 22), 2869860233);
  h3 = Math.imul(h1 ^ (h3 >>> 17), 951274213);
  h4 = Math.imul(h2 ^ (h4 >>> 19), 2716044179);
  return [(h1 ^ h2 ^ h3 ^ h4) >>> 0, (h2 ^ h1) >>> 0, (h3 ^ h1) >>> 0, (h4 ^ h1) >>> 0];
}

function sfc32(a, b, c, d) {
  return function () {
    a |= 0; b |= 0; c |= 0; d |= 0;
    const t = ((a + b) | 0) + d | 0;
    d = (d + 1) | 0;
    a = b ^ (b >>> 9);
    b = (c + (c << 3)) | 0;
    c = (c << 21) | (c >>> 11);
    c = (c + t) | 0;
    return (t >>> 0) / 4294967296;
  };
}

function makeRng(seed) {
  const [a, b, c, d] = cyrb128(String(seed));
  const next = sfc32(a, b, c, d);
  return {
    next,
    int: (min, max) => Math.floor(next() * (max - min + 1)) + min,
    pick: (arr) => arr[Math.floor(next() * arr.length)],
    digits: (n) => { let s = ''; for (let i = 0; i < n; i++) s += Math.floor(next() * 10); return s; },
  };
}

const NOMES = ['Ana', 'Bruno', 'Carla', 'Diego', 'Eduarda', 'Felipe', 'Gabriela', 'Henrique',
  'Isabela', 'João', 'Larissa', 'Marcos', 'Natália', 'Otávio', 'Patrícia', 'Rafael',
  'Sofia', 'Thiago', 'Vanessa', 'William'];
const SOBRENOMES = ['Silva', 'Santos', 'Oliveira', 'Souza', 'Costa', 'Pereira', 'Almeida',
  'Ferreira', 'Rodrigues', 'Gomes', 'Martins', 'Araújo', 'Ribeiro', 'Carvalho', 'Lima'];
const DOMINIOS = ['gmail.com', 'hotmail.com', 'outlook.com', 'yahoo.com.br', 'uol.com.br'];

const UFS = {
  AC: { cap: 'Rio Branco', ddd: [68], cep: [69900000, 69999999] },
  AL: { cap: 'Maceió', ddd: [82], cep: [57000000, 57999999] },
  AM: { cap: 'Manaus', ddd: [92, 97], cep: [69000000, 69299999] },
  AP: { cap: 'Macapá', ddd: [96], cep: [68900000, 68999999] },
  BA: { cap: 'Salvador', ddd: [71, 73, 74, 75, 77], cep: [40000000, 48999999] },
  CE: { cap: 'Fortaleza', ddd: [85, 88], cep: [60000000, 63999999] },
  DF: { cap: 'Brasília', ddd: [61], cep: [70000000, 72799999] },
  ES: { cap: 'Vitória', ddd: [27, 28], cep: [29000000, 29999999] },
  GO: { cap: 'Goiânia', ddd: [62, 64], cep: [72800000, 76799999] },
  MA: { cap: 'São Luís', ddd: [98, 99], cep: [65000000, 65999999] },
  MG: { cap: 'Belo Horizonte', ddd: [31, 32, 33, 34, 35, 37, 38], cep: [30000000, 39999999] },
  MS: { cap: 'Campo Grande', ddd: [67], cep: [79000000, 79999999] },
  MT: { cap: 'Cuiabá', ddd: [65, 66], cep: [78000000, 78899999] },
  PA: { cap: 'Belém', ddd: [91, 93, 94], cep: [66000000, 68899999] },
  PB: { cap: 'João Pessoa', ddd: [83], cep: [58000000, 58999999] },
  PE: { cap: 'Recife', ddd: [81, 87], cep: [50000000, 56999999] },
  PI: { cap: 'Teresina', ddd: [86, 89], cep: [64000000, 64999999] },
  PR: { cap: 'Curitiba', ddd: [41, 42, 43, 44, 45, 46], cep: [80000000, 87999999] },
  RJ: { cap: 'Rio de Janeiro', ddd: [21, 22, 24], cep: [20000000, 28999999] },
  RN: { cap: 'Natal', ddd: [84], cep: [59000000, 59999999] },
  RO: { cap: 'Porto Velho', ddd: [69], cep: [76800000, 76999999] },
  RR: { cap: 'Boa Vista', ddd: [95], cep: [69300000, 69389999] },
  RS: { cap: 'Porto Alegre', ddd: [51, 53, 54, 55], cep: [90000000, 99999999] },
  SC: { cap: 'Florianópolis', ddd: [47, 48, 49], cep: [88000000, 89999999] },
  SE: { cap: 'Aracaju', ddd: [79], cep: [49000000, 49999999] },
  SP: { cap: 'São Paulo', ddd: [11, 12, 13, 14, 15, 16, 17, 18, 19], cep: [1000000, 19999999] },
  TO: { cap: 'Palmas', ddd: [63], cep: [77000000, 77999999] },
};

const slug = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const pad = (n, len) => String(n).padStart(len, '0');

function cpfDv(base) {
  const start = base.length + 1;
  let sum = 0;
  for (let i = 0; i < base.length; i++) sum += base[i] * (start - i);
  const mod = (sum * 10) % 11;
  return mod >= 10 ? 0 : mod;
}

const W1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
const W2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
const charVal = (ch) => ch.charCodeAt(0) - 48; // '0'->0 ... 'A'->17 ... 'Z'->42

function cnpjDv(base, weights) {
  let sum = 0;
  for (let i = 0; i < base.length; i++) sum += charVal(base[i]) * weights[i];
  const mod = sum % 11;
  return mod < 2 ? 0 : 11 - mod;
}

function genCpf(rng, { mask = false } = {}) {
  let base;
  do { base = rng.digits(9).split('').map(Number); } while (base.every((d) => d === base[0]));
  const d1 = cpfDv(base);
  const d2 = cpfDv([...base, d1]);
  const full = base.join('') + d1 + d2;
  return mask ? full.replace(/(\d{3})(\d{3})(\d{3})(\d{2})/, '$1.$2.$3-$4') : full;
}

function genCnpj(rng, { mask = false, tipo = 'numerico' } = {}) {
  const alfa = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  let base = '';
  if (tipo === 'alfanumerico') {
    for (let i = 0; i < 8; i++) base += rng.pick(alfa.split(''));
    base += '0001'; // ordem da matriz
  } else {
    base = rng.digits(8) + '0001';
  }
  const d1 = cnpjDv(base, W1);
  const d2 = cnpjDv(base + d1, W2);
  const full = base + d1 + d2;
  return mask ? full.replace(/(..)(...)(...)(....)(..)/, '$1.$2.$3/$4-$5') : full;
}

function genCelular(rng, uf) {
  const ddd = uf ? rng.pick(UFS[uf].ddd) : rng.int(11, 99);
  const num = '9' + rng.digits(8);
  return `(${pad(ddd, 2)}) ${num.slice(0, 5)}-${num.slice(5)}`;
}

function genCep(rng, uf) {
  const [min, max] = uf ? UFS[uf].cep : [1000000, 99999999];
  const n = pad(rng.int(min, max), 8);
  return `${n.slice(0, 5)}-${n.slice(5)}`;
}

function genNome(rng) {
  return `${rng.pick(NOMES)} ${rng.pick(SOBRENOMES)}`;
}

function genEmail(rng, nome) {
  const [first, last] = (nome || genNome(rng)).split(' ');
  const suffix = rng.int(0, 1) ? String(rng.int(1, 999)) : '';
  return `${slug(first)}.${slug(last)}${suffix}@${rng.pick(DOMINIOS)}`;
}

function genPessoa(rng, { mask = false } = {}) {
  const uf = rng.pick(Object.keys(UFS));
  const nome = genNome(rng);
  const nasc = new Date(rng.int(1960, 2005), rng.int(0, 11), rng.int(1, 28));
  return {
    nome,
    cpf: genCpf(rng, { mask }),
    email: genEmail(rng, nome),
    celular: genCelular(rng, uf),
    nascimento: nasc.toISOString().slice(0, 10),
    endereco: { cep: genCep(rng, uf), uf, cidade: UFS[uf].cap },
  };
}

function withMany(fn) {
  fn.many = (count, opts = {}) => {
    if (!opts.unique) return Array.from({ length: count }, () => fn());
    const seen = new Set(), out = [];
    let guard = count * 30;
    while (out.length < count && guard-- > 0) {
      const v = fn();
      const key = typeof v === 'string' ? v : JSON.stringify(v);
      if (!seen.has(key)) { seen.add(key); out.push(v); }
    }
    if (out.length < count) throw new Error(`Não foi possível gerar ${count} valores únicos.`);
    return out;
  };
  return fn;
}

function buildApi(rng, seed) {
  return {
    seed,
    cpf: withMany((opts) => genCpf(rng, opts)),
    cnpj: withMany((opts) => genCnpj(rng, opts)),
    celular: withMany((uf) => genCelular(rng, uf)),
    cep: withMany((uf) => genCep(rng, uf)),
    nome: withMany(() => genNome(rng)),
    email: withMany(() => genEmail(rng)),
    pessoa: withMany((opts) => genPessoa(rng, opts)),
    as: (key) => buildApi(makeRng(`${seed}::${key}`), `${seed}::${key}`),
  };
}

/**
 * Cria um gerador determinístico. Mesma seed => mesma saída.
 * @param {string|number} [seed] omitido => aleatório a cada execução
 */
export function createGenerator(seed = Date.now() + '-' + Math.random()) {
  return buildApi(makeRng(String(seed)), String(seed));
}

export default createGenerator;