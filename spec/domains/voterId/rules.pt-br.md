# Título de eleitor (`voterId`)

> Proveniência: **consensus** · Status da fonte: **report** · Família: `check-digit-documents` · Catálogo: `voterId.isValid`, `voterId.format`, `voterId.parse`, `voterId.generate`, `voterId.getInfo` · Status: ship (D9, D18); números de 13 dígitos de SP e MG em espera (D9); formato de exibição é ponto em aberto
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O título de eleitor é o número de inscrição do eleitor. Tem 12 dígitos: 8 dígitos sequenciais, 2 dígitos do código da UF de emissão (01 a 28; 28 é o exterior) e 2 dígitos verificadores. O relatório dá este layout a partir da Resolução TSE 23.659/2021 e da Resolução TSE 20.132/1998 art. 10 (A4). O código da UF é o estado onde a inscrição foi emitida pela primeira vez. Ele não muda quando o eleitor se muda.

Todas as regras de dígito verificador aqui são consenso de nível 2, tiradas do relatório. O texto do TSE (Resolução 23.659/2021) devolveu HTTP 403 ao nosso cliente e não foi lido.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `res-tse-23659-2021` | Resolução TSE 23.659/2021 | 1 | não lida (o TSE devolveu 403) | report | O layout e a tabela de UF são citados a ela no A4. Pesos e a regra SP/MG não estão no texto, segundo o relatório. Revoga a Res. TSE 21.538/2003 (A4). Precisa existir antes de qualquer regra virar `official`. |
| `res-tse-20132-1998` | Resolução TSE 20.132/1998 art. 10 | 1 | art. 10, por trecho de busca (o sintse devolveu 403) | report | Trecho: 12 dígitos, UF 01 = SP, 02 = MG, os dois últimos são dígitos verificadores, o primeiro sobre a sequência e o segundo sobre a UF mais o primeiro, mod 11 (`rules.md` §4). Sem pesos, sem regra SP/MG. Pode estar revogada. Não confirmado (ponto em aberto 1). |
| `dr-a4` | Pesquisa profunda, seção A4 | 2 | `deep-research.txt` linhas 124-151 | read | Algoritmo completo, tabela de UF 01-28, pesos, regra SP/MG com resto 0 (consenso), a lacuna de 13 dígitos, 4 exemplos calculados. |

O que as fontes **não** resolvem: os pesos e a regra SP/MG num texto oficial; a forma de 13 dígitos; uma máscara de exibição.

Citações erradas, não readicionar: Lei 12.309/2010 (LDO 2011) e Lei 15.321/2025 art. 163 (LDO 2026, ocultação de CPF). Nenhuma das duas é lei do título de eleitor (`summary.md` §4c).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `voterId.isValid` | predicate | `(value: string, options?) -> bool` | `mode`: `permissive` (padrão) ou `strict` (D18, C-MODE-1) | `invalid_argument` para `mode` inválido; fora isso nenhum (retorna `false`) |
| `voterId.format` | format | `(value: string) -> string` | nenhuma; a saída é o ponto em aberto 3 | `invalid_input` |
| `voterId.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `voterId.generate` | generate | `(options?) -> string` | nenhuma | nenhum |
| `voterId.getInfo` | inspect | `(value: string) -> { uf: string }` (formato proposto, ponto em aberto 4) | nenhuma | `invalid_input`, `invalid_check_digit` |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 e C-NORM-8.
- Separadores (C-NORM-3): só o espaço ASCII. Nenhuma máscara é conhecida, então nenhum outro separador é declarado. `.` e `-` são caracteres inválidos (convenção, ponto em aberto 3).
- Alfabeto: dígitos ASCII `0`-`9`. Sem letras.
- Tamanho: exatamente 12 depois da normalização. A forma de 13 dígitos de SP e MG é uma espera (R9), não preenchimento.
- Forma canônica: 12 dígitos, por exemplo `102345670388`.
- Máscara de exibição: nenhuma em fonte que lemos. Ponto em aberto 3.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `voterId.R1` | A forma canônica tem 12 dígitos: posições 1-8 são a sequência, 9-10 são o código da UF, 11-12 são os dígitos verificadores DV1 e DV2. Qualquer outro tamanho é inválido (exceto a espera de R9) | todas | `dr-a4` (layout); `res-tse-20132-1998` art. 10 (trecho) | consensus | report |
| `voterId.R2` | O alfabeto são dígitos ASCII. Só o espaço ASCII é removido como separador (C-NORM-3). Qualquer outro caractere torna o valor inválido | todas | C-NORM-3 | convention | n/a |
| `voterId.R3` | O código da UF (posições 9-10) indica a UF de emissão. Códigos válidos: 01 SP, 02 MG, 03 RJ, 04 RS, 05 BA, 06 PR, 07 CE, 08 PE, 09 SC, 10 GO, 11 MA, 12 PB, 13 PA, 14 ES, 15 PI, 16 RN, 17 AL, 18 MT, 19 MS, 20 DF, 21 SE, 22 AM, 23 RO, 24 AC, 25 AP, 26 RR, 27 TO, 28 Exterior | isValid, generate, getInfo | `dr-a4` (tabela de UF) | consensus | report |
| `voterId.R4` | Um código de UF fora de 01-28 torna o valor inválido. O relatório dá a faixa "01 a 28" e nenhuma regra expressa de rejeição. Rejeitar os outros códigos é nossa leitura dessa faixa | isValid | `dr-a4` (faixa) | consensus | report |
| `voterId.R5` | DV1 (posição 11): s1 = Σ d[i] × (i + 2) para i = 1..8 (pesos 2, 3, …, 9 nos dígitos sequenciais). r1 = s1 mod 11. dv1 = mapa(r1, UF) da R7 | isValid, generate | `dr-a4` item 1; trecho da `res-tse-20132-1998` (primeiro DV sobre a sequência) | consensus | report |
| `voterId.R6` | DV2 (posição 12): s2 = 7 × d9 + 8 × d10 + 9 × dv1, em que d9 e d10 são os dígitos da UF e dv1 é o dígito DV1 como está escrito. r2 = s2 mod 11. dv2 = mapa(r2, UF) da R7. Este documento lê o dv1 como escrito, também no modo permissivo (ponto em aberto 5) | isValid, generate | `dr-a4` item 2; trecho (segundo DV sobre a UF mais o primeiro) | consensus | report |
| `voterId.R7` | Mapa de restos, usado para DV1 e DV2 (tabela abaixo). O resto 10 dá 0. O resto 0 dá 0, exceto para UF 01 e 02 (SP e MG): o estrito aceita só 1, o permissivo aceita 0 ou 1. Os outros restos dão o próprio resto | isValid, generate | `dr-a4` item 1 e item 2 (regra SP/MG, consenso); C-MODE-1, D18 | consensus | report |
| `voterId.R8` | `isValid` é `true` só se R1 a R4 valerem e dv1 e dv2 estiverem no mapa R7 do modo escolhido. O estrito aceita um subconjunto do permissivo (C-MODE-2) | isValid | R1-R7; D18 | consensus | report |
| `voterId.R9` | Números de 13 dígitos de SP e MG (9 dígitos sequenciais, UF, 2 dígitos verificadores) estão em espera. `isValid` retorna `false`. O relatório confirma que um validador de dados abertos aceita essa forma, mas não achou peso para a 9ª posição sequencial | isValid | D9; `dr-a4` (lacuna); holds do catálogo | convention | unconfirmed |
| `voterId.R10` | `getInfo` retorna a UF de emissão a partir do código da UF da R3. O código fica depois de uma transferência (A4). Para o código 28 o resultado é "Exterior", a redação do A4 | getInfo | `dr-a4` (tabela de UF, transferência) | consensus | report |
| `voterId.R11` | `getInfo` exige um valor válido (C-SIG-6). Dígito verificador errado dá `invalid_check_digit`. Formato errado dá `invalid_input`. O erro para UF fora de 01-28 e para a espera de 13 dígitos é o ponto em aberto 4 | getInfo | C-SIG-6, C-ERR-1 | convention | n/a |
| `voterId.R12` | `parse` retorna a forma canônica de 12 dígitos de um valor que cumpre R1 e R2 (só forma, C-SIG-2). Não confere a faixa de UF nem os dígitos verificadores | parse | C-SIG-2, C-NORM-6 | convention | n/a |
| `voterId.R13` | `format` retorna a máscara de exibição. Nenhuma fonte dá uma, então `format` não é especificado até o ponto em aberto 3 ser decidido | format | nenhuma | n/a | unconfirmed |
| `voterId.R14` | `generate` retorna um valor de 12 dígitos que cumpre R1 a R8 no modo estrito, então vale em todos os modos (C-MODE-3, C-SIG-5). Os dígitos da sequência são aleatórios uniformes. A UF é sorteada entre 01-28 (escolha nossa). A saída é só para teste: um número gerado pode pertencer a um eleitor real | generate | C-MODE-3, C-SIG-5, design G9 | convention | n/a |

**Mapa de restos para DV1 e DV2 (R7)**

| r (s mod 11) | UF diferente de 01 e 02 | UF 01 ou 02, estrito | UF 01 ou 02, permissivo |
|---|---|---|---|
| 0 | 0 | 1 | 0 ou 1 |
| 1 | 1 | 1 | 1 |
| 2 | 2 | 2 | 2 |
| 3 | 3 | 3 | 3 |
| 4 | 4 | 4 | 4 |
| 5 | 5 | 5 | 5 |
| 6 | 6 | 6 | 6 |
| 7 | 7 | 7 | 7 |
| 8 | 8 | 8 | 8 |
| 9 | 9 | 9 | 9 |
| 10 | 0 | 0 | 0 |

Repare que o DV é o próprio resto, não 11 menos o resto.

**Exemplo calculado (A4, `102345670388`, RJ):** sequência `10234567`, UF `03`, DV `88`. s1 = 1·2 + 0·3 + 2·4 + 3·5 + 4·6 + 5·7 + 6·8 + 7·9 = 195. r1 = 8, dv1 = 8. s2 = 0·7 + 3·8 + 8·9 = 96. r2 = 8, dv2 = 8. Os dois batem: válido nos dois modos.

## Casos de borda

- `""` e `"   "`: `isValid` false. `format` e `parse` lançam `invalid_input` (R1). Convenção.
- `"1023 4567 0388"`: os espaços saem, o valor fica canônico `102345670388`, válido (R2, C-NORM-3). Convenção.
- `"1023.4567.0388"` ou `"1023-4567-0388"`: `.` e `-` não são separadores neste domínio, então inválido (R2). Convenção. O ponto em aberto 3 decide se uma máscara os inclui.
- 11 dígitos, ou 12 dígitos com uma letra: inválidos (R1, R2).
- 13 dígitos: `isValid` false em todo caso. Para SP e MG é a espera da R9. Para as outras UFs é a R1.
- Dígitos de largura total ou árabe-índicos: inválidos (C-NORM-4).
- Zeros à esquerda contam: `"004356870906"` (UF 09, SC) é válido (C-NORM-1).
- UF `00`, ou `29` a `99`: `isValid` false (R4). Os dígitos verificadores podem bater; a UF decide. Exemplo: `102345672984` (sequência `10234567`, UF `29`, DVs `84`) tem DVs que batem com a sequência, e é inválido pela R4.
- UF `28` (Exterior): verificação normal. É válido quando os DVs batem. Exemplo: `102345672887` é válido. `getInfo` retorna "Exterior" (R10).
- Resto 0 em SP e MG: `"100000010116"` (SP, DV1 = 1) e `"100000080281"` (MG, DV2 = 1) são válidos nos dois modos. `"100000010108"` (SP, DV1 = 0) é válido no permissivo e inválido no estrito. `"100000080280"` (MG, DV2 = 0) é igual.
- Nenhuma fonte tem regra de dígitos iguais para o título. A biblioteca não acrescenta uma (sem convenção).
- Valor com mais de 256 caracteres: `isValid` false (C-NORM-8).
- Um inteiro em linguagem dinâmica: `isValid` false (C-NORM-1).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `102345670388` | isValid | true (nos dois modos) | R1, R3 (03 RJ), R5 (r1 = 8), R6 (r2 = 8) | secondary | `dr-a4` item 1 (s1 = 195, s2 = 96). Primeiro exemplo do relatório |
| `004356870906` | isValid | true (nos dois modos) | R5 (r1 = 10, dv1 = 0), R6 (r2 = 6) | secondary | `dr-a4` item 1 (s1 = 230, s2 = 72) |
| `100000010116` | isValid | true (nos dois modos) | R7 (SP, r1 = 0, dv1 = 1) | secondary | `dr-a4` item 1 (s1 = 11, s2 = 17) |
| `100000080281` | isValid | true (nos dois modos) | R7 (MG, r2 = 0, dv2 = 1) | secondary | `dr-a4` item 2 (s1 = 74, s2 = 88) |
| `100000010108` | isValid | true (permissivo), false (estrito) | R7 (SP, r1 = 0, dv1 = 0), R6 (s2 = 8, r2 = 8) | derived | calculado aqui |
| `100000080280` | isValid | true (permissivo), false (estrito) | R7 (MG, r2 = 0, dv2 = 0) | derived | calculado aqui |
| `100000010302` | isValid | true (nos dois modos) | R7 (UF 03, resto 0 dá 0: não é SP nem MG), R6 (r2 = 2) | derived | calculado aqui (s1 = 11, s2 = 24) |
| `102345670389` | isValid | false | R6 (dv2 deve ser 8) | derived | `getInfo` dá `invalid_check_digit` |
| `102345672984` | isValid | false | R4 (UF 29) | derived | DVs batem com a sequência; UF fora da faixa |
| `102345672887` | isValid | true | R3 (UF 28, Exterior) | derived | calculado aqui (s1 = 195, s2 = 150) |
| `1023456703888` | isValid | false | R9 (13 dígitos) | convention | espera (D9) |
| `10234567038` | isValid | false | R1 | convention | C-NORM-7 |
| `102345670388` | getInfo | `{ uf: "RJ" }` | R10 | derived | tabela de UF, `dr-a4` |
| `004356870906` | getInfo | `{ uf: "SC" }` | R10 | derived | tabela de UF, `dr-a4` |
| `1023 4567 0388` | parse | `102345670388` | R12 | convention | C-NORM-3 |
| `10234567038` | parse | erro `invalid_input` | R1 | convention | C-NORM-7 |
| n/a | generate | 12 dígitos, `isValid` true no modo estrito | R14 | model | propriedade (oráculo) |

Ida e volta (C-SIG-3, depende do ponto em aberto 3): para todo `x` em que `parse(x)` funciona, `isValid(x) == isValid(parse(x))`.

## Pontos em aberto

1. **Texto do TSE.** A Resolução 23.659/2021 não foi lida (403). A Resolução 20.132/1998 é conhecida só por um trecho de busca e pode estar revogada (`rules.md` §4). Até lermos um texto do TSE, toda regra aqui é `consensus`, e nada é `official`. Pietro: achar um texto legível (outro caminho de rede, uma cópia do DJe, ou o rascunho de consolidação do TSE de 2026 que pode substituir a Res. 23.659, não confirmado).
2. **Regra SP e MG (R7).** O relatório diz que a regra não está no texto do TSE. É um consenso de validadores de dados abertos. O padrão é o permissivo (D18). Pietro: confirmar que o padrão continua permissivo, e se o `strict` deve recusar o caso 0 ou só aceitar 1.
3. **Máscara de exibição (R13, `format`).** Nenhuma fonte dá máscara. Opções: só os 12 dígitos canônicos, ou uma máscara do texto do TSE quando lido. Pietro decide. Até lá `format` não é especificado.
4. **Formato e erros de `getInfo` (R10, R11).** O formato `{ uf }` é proposta nossa. O relatório dá só o nome da UF. Para o código 28 o relatório dá "Exterior" e nenhum código de duas letras. Não está decidido o erro para UF fora de 01-28 nem para o valor de 13 dígitos de SP e MG. Pietro decide o formato, o texto do código 28 e os erros.
5. **DV2 usa o DV1 como escrito (R6).** O A4 diz que a soma do DV2 usa o dígito DV1. No modo permissivo o dígito pode ser 0 ou 1, então o DV2 depende de qual está escrito. Lemos como escrito. Um validador que usa o DV1 calculado daria resultado diferente para `100000010108`. Confirmar quando o texto do TSE for lido.
6. **Forma de 13 dígitos de SP e MG (R9).** O peso da 9ª posição sequencial não está em nenhuma fonte que temos. Formatar e fazer parse de 13 dígitos não está decidido (`invalid_input` ou `unsupported`). Bloqueia a verificação completa de SP e MG (espera D9).
7. **Citações erradas.** Lei 12.309/2010 e Lei 15.321/2025 art. 163 não são lei do título (`summary.md` §4c). Não readicionar.
