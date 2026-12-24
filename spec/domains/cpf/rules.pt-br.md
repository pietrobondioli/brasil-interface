# CPF (`cpf`)

> Catálogo (gerado, não editar): família `check-digit-documents` · `cpf.format` (consensus, cited), `cpf.generate` (consensus, cited), `cpf.getInfo` (consensus, cited), `cpf.isValid` (consensus, cited), `cpf.parse` (consensus, cited)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CPF (Cadastro de Pessoas Físicas) é o número da Receita Federal para pessoa física. Tem 11 dígitos: 9 dígitos de base e 2 dígitos verificadores, exibidos como `000.000.000-00`. Desde a Lei 14.534/2023 é o identificador único do cidadão nas bases públicas, e a nova Carteira de Identidade Nacional (CIN) usa o CPF como número (Decreto 10.977/2022). Não existe CPF alfanumérico: a mudança alfanumérica de 2026 vale só para o CNPJ.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `lei-14534-2023` | Lei 14.534/2023 | 1 | art. 1 | cited | CPF como identificador único e definitivo. Só escopo, sem regra de dígito |
| `dr-a1` | Compilação secundária de pesquisa (dez. 2026), A1 CPF/CNPJ | 2 | Seção A1, parte CPF | read | Algoritmo (pesos, mapa de restos), rejeição de dígitos repetidos, região do 9º dígito, 4 exemplos |
| `obmep-cpf` | OBMEP clubes, "A matemática dos CPFs" | 2 | página inteira | read | Didático. A variante (últimos 9 dígitos, pesos 10..2) dá o mesmo resultado porque 11 × d ≡ 0 (mod 11) |
| `lei-15321-2025` | Lei 15.321/2025 (LDO 2026) | 1 | art. 163 | read | Ocultação de CPF em dados publicados. Só regra de exibição, nunca fonte de validade |
| `lean-cpf-model` | Modelo Lean do dígito verificador do CPF | n/a | contagem exaustiva e testemunha em Lean | read | Verificado por máquina: algumas trocas de um dígito passam (R11) |

O que as fontes **não** resolvem: nenhum texto da Receita que lemos traz o algoritmo do dígito verificador nem o mapa de restos (a IN RFB 2.172/2024 só aparece por base jurídica secundária, segundo `dr-a1`). A regra abaixo é o algoritmo de consenso. O selo `official` depende do texto da Receita (DEC-61).

Citações erradas, não readicionar: Lei 12.309/2010 (LDO 2011), Lei 14.194/2021 (lei orçamentária), Lei 15.321/2025 como fonte de validade.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `cpf.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `cpf.format` | format | `(value: string, options?) -> string` | `obfuscate: bool = false` | `invalid_input`, `invalid_argument` (só opção ruim) |
| `cpf.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cpf.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (só opção ruim) |
| `cpf.getInfo` | inspect | `(value: string) -> record<CpfInfo>` where `CpfInfo = { fiscalRegion: string, states: list<string> }` | nenhuma | `invalid_input`, `invalid_check_digit` |

## Normalização

- Valem C-NORM-1 a C-NORM-4, C-NORM-7 e C-NORM-8.
- Separadores (C-NORM-3): `.`, `-`, espaço ASCII.
- Alfabeto: dígitos ASCII `0`-`9` em todas as posições. Sem letras.
- Tamanho: exatamente 11 depois da normalização. Sem preenchimento: `"191"` não é `00000000191`.
- Forma canônica: 11 dígitos, `17286809725`.
- Máscara de exibição: `000.000.000-00`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cpf.R1` | Depois da normalização o valor tem exatamente 11 dígitos ASCII | todas | `dr-a1` (tamanho); C-NORM-1..8 | consensus | cited |
| `cpf.R2` | Os separadores são `.`, `-` e espaço, em qualquer posição e quantidade. Qualquer outro caractere torna o valor inválido | todas | C-NORM-3 | convention | n/a |
| `cpf.R3` | DV1 (posição 10): pesos 10,9,8,7,6,5,4,3,2 nas posições 1-9; s1 = Σ; r1 = s1 mod 11; DV1 = 0 se r1 ∈ {0,1}, senão 11 − r1 | isValid, generate, getInfo | `dr-a1` | consensus | cited |
| `cpf.R4` | DV2 (posição 11): pesos 11,10,9,8,7,6,5,4,3,2 nas posições 1-10 (com o DV1); s2 = Σ; r2 = s2 mod 11; DV2 = 0 se r2 ∈ {0,1}, senão 11 − r2 | isValid, generate, getInfo | `dr-a1` | consensus | cited |
| `cpf.R5` | Um valor com os 11 dígitos iguais (`00000000000` a `99999999999`) é inválido, mesmo passando em R3 e R4 | isValid, generate, getInfo | `dr-a1` ("devem ser rejeitadas por inexistirem na base da RFB") | consensus | cited |
| `cpf.R6` | A posição 9 é a região fiscal que emitiu o CPF. É só informação e nunca torna um CPF inválido. `fiscalRegion` é o próprio dígito (`0` é a 10ª região). `states` lista as UFs da região só quando uma fonte as confirma; os dígitos 5 a 8 dão `states: []` (DEC-76) | getInfo | `dr-a1` | consensus | cited |
| `cpf.R7` | `format` devolve `ddd.ddd.ddd-dd` para um valor que cumpre R1 e R2. Não confere R3-R5 (C-SIG-2) | format | C-SIG-2, `dr-a1` (máscara) | consensus | cited |
| `cpf.R8` | `format` com `obfuscate: true` troca as posições 1-3 e 10-11 por `*`: `***.ddd.ddd-**` | format | `lei-15321-2025` art. 163 | official | read |
| `cpf.R9` | `parse` devolve a forma canônica de um valor que cumpre R1 e R2. Não confere R3-R5 | parse | C-SIG-2, C-NORM-6 | convention | n/a |
| `cpf.R10` | `generate` devolve um valor que cumpre R1, R3, R4 e R5, na forma canônica salvo `formatted: true`. Os 9 dígitos de base são aleatórios uniformes. Só para teste: um CPF gerado pode pertencer a uma pessoa real | generate | C-SIG-5 | convention | n/a |
| `cpf.R11` | Limite conhecido: R3 + R4 não detectam toda troca de um dígito. Uma troca na posição 1 ou 6 pode manter os dois DVs válidos. As outras posições são sempre detectadas. A documentação, o `explain` da CLI e o modelo Lean dizem isso; nenhuma prova afirma o contrário | docs, Lean | `lean-cpf-model` (contagem exaustiva, testemunha em Lean) | model | read |

Mapa de restos de R3 e R4, completo (sem mapa padrão assumido):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Tabela de regiões de R6 (posição 9):

| Dígito | UFs | Status |
|---|---|---|
| 1 | DF, GO, MS, MT, TO | cited (`dr-a1`) |
| 2 | AC, AM, AP, PA, RO, RR | cited |
| 3 | CE, MA, PI | cited |
| 4 | AL, PB, PE, RN | cited |
| 5 | nenhuma devolvida (`states: []`) | não confirmado: `dr-a1` diz só "além das regiões 5–8". Pista, não devolvida: BA, SE |
| 6 | nenhuma devolvida | não confirmado (idem). Pista: MG |
| 7 | nenhuma devolvida | não confirmado (idem). Pista: ES, RJ |
| 8 | nenhuma devolvida | não confirmado (idem). Pista: SP |
| 9 | PR, SC | cited |
| 0 | RS | cited |

A Receita alerta contra recusar um cadastro só pelo 9º dígito (`dr-a1`), por isso R6 nunca entra no `isValid`.

Exemplo calculado (`172.868.097-25`):

- R3: 1·10 + 7·9 + 2·8 + 8·7 + 6·6 + 8·5 + 0·4 + 9·3 + 7·2 = 262. r1 = 262 mod 11 = 9. DV1 = 11 − 9 = 2.
- R4: 1·11 + 7·10 + 2·9 + 8·8 + 6·7 + 8·6 + 0·5 + 9·4 + 7·3 + 2·2 = 314. r2 = 314 mod 11 = 6. DV2 = 11 − 6 = 5.
- Os DVs `25` conferem: válido. A posição 9 é `7`: região 7, cujas UFs nenhuma fonte confirma, então `getInfo` devolve `{ fiscalRegion: "7", states: [] }`.

Exemplo no ramo r < 2 (`123.456.789-09`, de `dr-a1`): s1 = 210, r1 = 1, DV1 = 0; s2 = 255, r2 = 2, DV2 = 9.

## Casos de borda

- `""` e `"   "`: `isValid` false; `format` e `parse` lançam `invalid_input` (R1). Convenção.
- `"172.868.097-25"`, `"17286809725"`, `" 172.868.097-25 "`, `"172 868 097 25"`, `"172.868097-25"`: todos normalizam para `17286809725`, válido (R2). Convenção.
- `"172/868/097-25"`: `/` não é separador de CPF, então inválido (R2). Convenção (DEC-11).
- `"172.868.097-2a"` ou qualquer letra: inválido (R1). Maiúscula ou minúscula, tanto faz.
- `"１７２８６８０９７２５"` (dígitos de largura total) ou dígitos árabe-índicos: inválido (C-NORM-4).
- `"1728680972"` (10 dígitos) ou `"172868097250"` (12 dígitos): inválido (R1). Sem preenchimento, sem corte.
- `"191"`: inválido. `"00000000191"`: válido (R3, R4). Zeros à esquerda contam (C-NORM-1).
- O número `17286809725` passado numa linguagem dinâmica: `isValid` false, as outras funções `invalid_input` (C-NORM-1, DEC-10).
- `"11111111111"`: passa em R3 e R4 (r1 = r2 = 10, os dois DVs dão 1) e só é inválido por R5. `"00000000000"`: passa em R3 e R4 (somas 0), só é inválido por R5. Todo valor de dígitos iguais passa em R3 e R4; por isso existe R5.
- `"17286809726"`: DV2 errado, inválido (R4). `getInfo` lança `invalid_check_digit`.
- `"12345678900"`: DVs errados (esperado `09`). `format` ainda devolve `123.456.789-00` (R7, só forma); `isValid` false.
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).
- `format("17286809725", { obfuscate: true })` = `***.868.097-**` (R8).
- `"00000000604"` e `"10000000604"` são ambos válidos (R11, posição 1). `"95917961700"` e `"95917061700"` são ambos válidos (R11, posição 6).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `886.771.867-35` | isValid | true | R1-R5 | secondary | exemplo de `dr-a1` (s1 = 360, s2 = 424) |
| `186.515.909-38` | isValid | true | R1-R5 | secondary | `dr-a1` (s1 = 250, s2 = 300) |
| `579.387.356-20` | isValid | true | R4 (r2 = 0) | secondary | `dr-a1` (s1 = 328, s2 = 385) |
| `123.456.789-09` | isValid | true | R3 (r1 = 1) | secondary | `dr-a1` (s1 = 210, s2 = 255) |
| `172.868.097-25` | isValid | true | R1-R5 | derived | calculado acima |
| `00000000191` | isValid | true | R1, R3 (r1 = 2), R4 (r2 = 10) | derived | s1 = 2, s2 = 21 |
| `17286809726` | isValid | false | R4 | derived | DV2 deve ser 5 |
| `12345678900` | isValid | false | R3 | derived | DVs devem ser 09 |
| `11111111111` | isValid | false | R5 | secondary | `dr-a1` (regra dos dígitos iguais) |
| `00000000000` | isValid | false | R5 | secondary | `dr-a1` |
| `1728680972` | isValid | false | R1 | convention | C-NORM-7 |
| `172/868/097-25` | isValid | false | R2 | convention | C-NORM-3 |
| `17286809725` | format | `172.868.097-25` | R7 | derived | máscara |
| `12345678900` | format | `123.456.789-00` | R7 | convention | C-SIG-2 |
| `17286809725` + `obfuscate` | format | `***.868.097-**` | R8 | official | `lei-15321-2025` art. 163 |
| `172.868.097-25` | parse | `17286809725` | R9 | convention | C-NORM-6 |
| `172868097` | parse | erro `invalid_input` | R1 | convention | C-NORM-7 |
| n/a | generate | 11 dígitos, `isValid` true, não todos iguais | R10 | model | propriedade (oráculo) |
| `{formatted: true}` | generate | casa com `^\d{3}\.\d{3}\.\d{3}-\d{2}$` e `isValid` true | R10 | model | propriedade |
| `172.868.097-25` | getInfo | `{ fiscalRegion: "7", states: [] }` | R6 | convention | DEC-76 |
| `12345678577` | getInfo | `{ fiscalRegion: "5", states: [] }` | R6 | convention | DEC-76 |
| `12345678909` | getInfo | `{ fiscalRegion: "9", states: ["PR", "SC"] }` | R6 | derived | `dr-a1` |
| `12345678062` | getInfo | `{ fiscalRegion: "0", states: ["RS"] }` | R6 | derived | `dr-a1` |
| `11111111111` | getInfo | erro `invalid_input` (todos iguais é erro de forma) | R5 | convention | C-SIG-6 |
| `00000000191` | getInfo | `{ fiscalRegion: "1", states: ["DF", "GO", "MS", "MT", "TO"] }` | R6 | derived | `dr-a1` |
| `17286809726` | getInfo | erro `invalid_check_digit` | C-SIG-6 | convention | n/a |
| `00000000604` / `10000000604` | isValid | true / true | R11 | model | testemunha de `lean-cpf-model` |

Propriedades de ida e volta (conformidade e Lean, C-SIG-3): para todo `x` com `parse(x)` ok, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`; `isValid(generate()) == true` em toda geração.

## Pontos em aberto

1. **Texto da Receita.** Em aberto: algum texto da Receita traz o algoritmo e o mapa de restos (DEC-61)? Até lá a função é `consensus`. Só bloqueia o selo `official`, não o lançamento.
2. **R5 por regra ou por convenção.** Decidido como regra de consenso (DEC-19), porque `dr-a1` a afirma. O modelo Lean codifica R5 como predicado separado, e o oráculo a aplica.
3. **R6 dígitos 5-8** não estão nas nossas fontes. Decidido: `getInfo` devolve `states: []` para eles (DEC-76). Uma fonte da Receita para o mapeamento preencheria essas linhas como mudança minor da spec.
4. **R11** é um limite documentado, segundo o modelo Lean. Nenhuma prova pode afirmar detecção universal de troca de um dígito.
5. **`obfuscate`** segue uma lei orçamentária anual (LDO). Se uma LDO futura mudar o padrão, R8 muda como versão minor da spec (C-VER-2).
