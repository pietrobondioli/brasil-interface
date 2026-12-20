# CNH, número da Carteira Nacional de Habilitação (`cnh`)

> Proveniência: **consensus** · Status da fonte: **report** · Família: `check-digit-documents` · Catálogo: `cnh.isValid`, `cnh.format`, `cnh.parse`, `cnh.generate` · Status: ship (D12); formato de exibição é ponto em aberto
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O número da CNH é o registro nacional da habilitação (registro nacional, gerado pelo sistema da BINCO e vedada a reutilização). A Resolução CONTRAN 1.020/2025 art. 10 I dá a estrutura: nove caracteres e dois dígitos verificadores, ou seja, 11 posições. O mesmo artigo traz outros dois identificadores do documento: o espelho (nove caracteres e um dígito verificador, art. 10 II) e o número do formulário RENACH (11 caracteres, art. 10 III). Este documento cobre só o número de registro de 11 posições.

A regra do dígito verificador não está em nenhum texto oficial que lemos. Ela vem do relatório de pesquisa profunda (A3), um consenso de nível 2 da BINCO e das práticas dos DETRANs.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `res-contran-1020-2025` | Resolução CONTRAN 1.020/2025 | 1 | Art. 10, I e II (p. 3 do PDF) | read | Só estrutura: 9 caracteres + 2 dígitos verificadores (I); 9 caracteres + 1 dígito verificador no espelho (II). Diz "caracteres", não "dígitos" (ponto em aberto 1). Sem pesos, sem regra de dígito. O art. 140 XIII cita "1.008, de 24 de abril de 2004" (o ano parece errado, não usado aqui). Art. 142 não lido. |
| `res-contran-886-2021` | Resolução CONTRAN 886/2021 | 1 | Art. 4, III e §1 | read | Texto: "O dígito é calculado pelo sistema DSR, utilizando rotina denominada 'módulo 11' e sempre que o resto da divisão for 0 (zero) ou 1 (um), o dígito será 0 (zero)." Sem pesos, sem posições. Nossa leitura (`rules.md` §1) diz que essa regra vale para o número do formulário RENACH. O `sources-2.md` (linha 050) diz que vale para o registro nacional de 2 dígitos, o espelho e o RENACH. Conflito (ponto em aberto 5). Nenhuma regra abaixo cita essa fonte. |
| `dr-a3` | Pesquisa profunda, seção A3 | 2 | `deep-research.txt` linhas 91-123 | read | Algoritmo completo (pesos, passo dsc), rejeição de dígitos repetidos, variante rejeitada, 5 exemplos calculados. Consenso, não oficial. |
| `res-contran-192-2006` | Resolução CONTRAN 192/2006 | 1 | não lida | unconfirmed | **Id novo proposto** (não está em `sources.json`). O relatório diz que ela foi revogada e trazia os pesos antigos. O texto não estava nos registros coletados (`deep-research.txt` A3, `rules.md` §1). Precisa existir antes de R4 e R5 virarem `official`. |

O que as fontes **não** resolvem: os pesos do dígito verificador num texto oficial, se a CNH pode ter letras e o formato de exibição.

Citações erradas, não readicionar: Lei 12.309/2010 (LDO 2011) e Lei 15.321/2025 art. 163 (LDO 2026, ocultação de CPF). Nenhuma das duas é lei da CNH (`summary.md` §4c). A afirmação do desenho "5 de cada 1.000 bases" não bate com os 91 por 1.000 que medimos (ver R5 e ponto em aberto 3).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `cnh.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `cnh.format` | format | `(value: string, options?) -> string` | ponto em aberto (nenhuma fonte traz máscara) | `invalid_input` |
| `cnh.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cnh.generate` | generate | `(options?) -> string` | `formatted` só se a máscara for decidida (ponto em aberto 2) | nenhum |

Sem opção `mode`: nenhuma fonte dá uma leitura estrita e outra permissiva (C-MODE-1).

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-8.
- Separadores (C-NORM-3): só o espaço ASCII. Nenhuma máscara é conhecida, então nenhum outro separador é declarado. `.` e `-` são caracteres inválidos (convenção, ponto em aberto 2).
- Alfabeto: dígitos ASCII `0`-`9` (provisório, ver R2). Letras: ponto em aberto 1.
- Tamanho: exatamente 11 depois da normalização. Sem preenchimento (C-NORM-7).
- Caixa: nenhuma letra é aceita por enquanto, então C-NORM-5 não tem efeito. Vale se as letras forem confirmadas.
- Forma canônica: 11 dígitos, por exemplo `62472927637`.
- Máscara de exibição: nenhuma em fonte que lemos. Ponto em aberto 2.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cnh.R1` | O número tem 11 posições: as posições 1-9 são a base (BINCO), as posições 10-11 são os dígitos verificadores DV1 e DV2. Qualquer outro tamanho é inválido | todas | `res-contran-1020-2025` art. 10, I | official | read |
| `cnh.R2` | O alfabeto são os dígitos ASCII `0`-`9`. A Resolução 1.020 diz "caracteres", então letras podem ser permitidas. Até ler a regra, uma letra torna o valor inválido | todas | `res-contran-1020-2025` art. 10, I; C-NORM-3 | convention | unconfirmed |
| `cnh.R3` | Só o espaço ASCII é removido como separador (C-NORM-2, C-NORM-3). Qualquer outro caractere que não seja dígito torna o valor inválido | todas | C-NORM-3 | convention | n/a |
| `cnh.R4` | DV1 (posição 10): s1 = Σ d[i] × (9 − i) para i = 0..8 (pesos 9, 8, …, 1 nas posições 1-9). r1 = s1 mod 11. Se r1 = 10, então dv1 = 0 e dsc = 2. Senão dv1 = r1 e dsc = 0. Mapa completo na tabela abaixo | isValid, generate | `dr-a3` item 1 | consensus | report |
| `cnh.R5` | DV2 (posição 11): s2 = Σ d[i] × (i + 1) para i = 0..8 (pesos 1, …, 9 nas posições 1-9; o DV1 não entra na soma). r2 = s2 mod 11. x2 = r2 − dsc. Se x2 < 0, x2 = x2 + 11. dv2 = 0 se x2 ≥ 10, senão dv2 = x2. Mapa completo na tabela abaixo | isValid, generate | `dr-a3` item 2 | consensus | report |
| `cnh.R6` | Um número cujos 11 dígitos são todos iguais é inválido, mesmo que DV1 e DV2 batam. Exemplo: `00000000000` | isValid, generate | `dr-a3` item 2 ("rejeitando-se sequências de 11 dígitos repetidos") | consensus | report |
| `cnh.R7` | `isValid` retorna `true` só se R1 a R5 valerem (DV1 e DV2 iguais aos valores calculados) e R6 não se aplicar | isValid | R1-R6 | consensus | report |
| `cnh.R8` | A variante do site toolsgratis.com.br não é usada. Ela inverte os pesos (1..9 no DV1, 9..1 no DV2) e soma o dsc em vez de subtrair. Falha no vetor de ouro do relatório `62472927637` (o DV1 dela dá 7, o DV1 real é 3) e em registros reais de DETRAN | n/a | `dr-a3` (cita a variante) | convention | report |
| `cnh.R9` | `format` retorna a máscara de exibição. Nenhuma fonte dá uma, então `format` não é especificado até o ponto em aberto 2 ser decidido | format | nenhuma | n/a | unconfirmed |
| `cnh.R10` | `parse` retorna a forma canônica de 11 dígitos de um valor que cumpre R1-R3. Não confere R4-R7 (C-SIG-2) | parse | C-SIG-2, C-NORM-6 | convention | n/a |
| `cnh.R11` | `generate` retorna um valor que cumpre R1-R3 e R4-R7. Os 9 dígitos da base são aleatórios uniformes. A saída é só para teste: uma CNH gerada pode pertencer a uma pessoa real | generate | C-SIG-5, design G9 | convention | n/a |

**Mapa de restos do DV1 (R4)**

| r1 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dv1 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 0 |
| dsc | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |

**Mapa de restos do DV2 (R5)**

| r2 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dv2 com dsc = 0 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 0 |
| dv2 com dsc = 2 | 9 | 0 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |

Com dsc = 2, o x2 intermediário é r2 − 2, somado a 11 quando dá negativo. Para r2 = 0, x2 = 9. Para r2 = 1, x2 = 10, então dv2 = 0.

**Exemplo calculado (A3, ramo dsc = 2, `98765432109`):** s1 = 9·9 + 8·8 + 7·7 + 6·6 + 5·5 + 4·4 + 3·3 + 2·2 + 1·1 = 285. r1 = 285 mod 11 = 10, então dv1 = 0 e dsc = 2. s2 = 9·1 + 8·2 + 7·3 + 6·4 + 5·5 + 4·6 + 3·7 + 2·8 + 1·9 = 165. r2 = 0, x2 = 0 − 2 + 11 = 9, dv2 = 9. Os DVs `09` batem: válido.

**Exemplo calculado (ramo dsc = 0, `62472927637`):** s1 = 212, r1 = 3, dv1 = 3, dsc = 0. s2 = 238, r2 = 7, dv2 = 7. Os DVs `37` batem: válido.

## Casos de borda

- `""` e `"   "`: `isValid` false. `format` e `parse` lançam `invalid_input` (R1). Convenção.
- `"62472 927637"` e `" 62472927637 "`: normalizam para `62472927637`, válido (R3, C-NORM-2). Convenção.
- `"624.729.276-37"`: `.` e `-` não são separadores neste domínio, então inválido (R3). Convenção. O ponto em aberto 2 decide se uma máscara os inclui.
- `"6247292763"` (10 dígitos) e `"624729276370"` (12 dígitos): inválidos (R1). Sem preenchimento, sem corte.
- `"6247292763A"`, ou qualquer letra: inválido até o ponto em aberto 1 ser decidido (R2).
- Dígitos de largura total (`"６２４７２９２７６３７"`) ou dígitos árabe-índicos: inválidos (C-NORM-4).
- Zero à esquerda: `"01234567807"` é válido (R4, R5, ramo dsc = 2). Zeros à esquerda contam (C-NORM-1).
- Dígitos iguais: `"11111111111"` e `"00000000000"` passam em R4 e R5 (os dois DVs batem) e são inválidos só por R6.
- `"98765432100"`: o DV2 deve ser 9, então inválido (R5). O brazilian-utils retorna válido. Ponto em aberto 3.
- Um espelho de 10 caracteres, ou um número de formulário RENACH de 11 caracteres, passado como valor de CNH: o espelho é inválido (R1). Número RENACH fica fora do escopo.
- Valor com mais de 256 caracteres: `isValid` false (C-NORM-8).
- Um inteiro em linguagem dinâmica: `isValid` false (C-NORM-1).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `62472927637` | isValid | true | R4 (r1 = 3), R5 (r2 = 7) | secondary | `dr-a3` item 2 (s1 = 212, s2 = 238). Vetor de ouro no relatório |
| `54321987682` | isValid | true | R4 (r1 = 8), R5 (r2 = 2) | secondary | `dr-a3` item 2 (s1 = 195, s2 = 255) |
| `98765432109` | isValid | true | R4 (r1 = 10, dsc = 2), R5 (r2 = 0, dv2 = 9) | secondary | `dr-a3` item 2 (s1 = 285, s2 = 165) |
| `01234567807` | isValid | true | R4 (r1 = 10, dsc = 2), R5 (r2 = 9, dv2 = 7) | secondary | `dr-a3` item 2 (s1 = 120, s2 = 240) |
| `32771318490` | isValid | true | R4 (r1 = 9), R5 (r2 = 10, dv2 = 0) | secondary | `dr-a3` item 2 (s1 = 174, s2 = 186) |
| `00000018200` | isValid | true | R4 (r1 = 10, dsc = 2), R5 (r2 = 1, x2 = 10, dv2 = 0) | derived | calculado aqui (s1 = 21, s2 = 89) |
| `62472927630` | isValid | false | R5 | derived | DV2 deve ser 7 |
| `98765432100` | isValid | false | R5 | derived | DV2 deve ser 9 (dsc = 2, r2 = 0). O brazilian-utils diz válido |
| `00000000000` | isValid | false | R6 | derived | DVs `00` batem; só R6 falha |
| `11111111111` | isValid | false | R6 | derived | DVs `11` batem; só R6 falha |
| `6247292763` | isValid | false | R1 | convention | C-NORM-7 |
| `624.729.276-37` | isValid | false | R3 | convention | C-NORM-3 |
| `62472 927637` | parse | `62472927637` | R10 | convention | C-NORM-6 |
| `6247292763` | parse | erro `invalid_input` | R1 | convention | C-NORM-7 |
| `62472927637` | format | ponto em aberto 2 | R9 | n/a | sem máscara |
| n/a | generate | 11 dígitos, `isValid` true, não todos iguais | R11 | model | propriedade (oráculo) |

Ida e volta (C-SIG-3, depende do ponto em aberto 2): para todo `x` em que `parse(x)` funciona, `isValid(x) == isValid(parse(x))`.

## Pontos em aberto

1. **Letras (R2).** A Resolução 1.020 art. 10 I diz "caracteres", não "dígitos". Letras podem ser permitidas. Até lermos a regra, R2 trata letras como inválidas. Isso é convenção, não leitura da lei. Pietro: decidir se mantemos só dígitos até termos uma fonte. Bloqueia `official` só para R2. Impacto de contrato 5 e D12 (`summary.md`).
2. **Máscara de exibição (R9, `format`, `generate` com `formatted`).** Nenhuma fonte traz máscara para a CNH. Opções: só a forma canônica de 11 dígitos, ou uma máscara de fonte posterior. Não inventamos uma. Pietro decide. Até lá `format` não é especificado.
3. **Três leituras divergem.** (a) A forma com dsc (A3, nossa reconstrução em `rules.md` §1) e a v1 concordam nas bases que amostramos. (b) O brazilian-utils não tem passo dsc. (c) Em 300.000 bases aleatórias, as duas leituras diferem em 91 por 1.000. A diferença é exatamente a fatia de r1 = 10 (1/11): toda base assim recebe um DV2 diferente sem o dsc. Isso torna errada a afirmação "5 de cada 1.000" do desenho, §12 (`summary.md` §4c). O caso de conflito `98765432100` é inválido pela forma com dsc e pela v1, e válido pelo brazilian-utils. Pietro: decidir depois que R4 e R5 forem conferidos com um texto oficial. Até lá vale a forma com dsc (D12).
4. **Resolução 192/2006 (R4, R5).** O relatório diz que essa resolução trazia os pesos antigos e foi revogada. O texto não foi coletado. Próximo passo: achar o texto (`rules.md` §1, recomendação 2). É o único lugar que conhecemos para os pesos.
5. **Escopo da Resolução 886/2021.** Nossa leitura (`rules.md` §1) diz que o art. 4 §1 cobre o número do formulário RENACH. O `sources-2.md` diz que cobre o registro nacional de 2 dígitos. O relatório (A3) a cita para a estrutura 9 + 2. O catálogo a cita para `cnh.*`. Pietro: decidir se ela continua em `sources.json` para a CNH. A citação acima é do `rules.md`; a redação no `sources-2.md` é um pouco diferente, então conferir no PDF.
6. **Regra de dígitos iguais (R6).** Afirmada pelo A3 (consenso). Pietro pode preferir rótulo de convenção, como a R5 do CPF (`spec/domains/cpf/rules.pt-br.md`, ponto em aberto 2).
7. **Nota do catálogo.** A nota diz "estrutura oficial (Res. 1.020/2025 art. 10, lida)". Isso cobre só R1. R2 não está confirmada. R4 a R7 são consenso.
