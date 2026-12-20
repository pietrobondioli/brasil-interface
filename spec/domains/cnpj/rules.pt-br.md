# CNPJ (`cnpj`)

> Proveniência: **consensus** · Status da fonte: **read** · Família: `check-digit-documents` · Catálogo: `cnpj.isValid`, `cnpj.format`, `cnpj.parse`, `cnpj.generate`, `cnpj.getInfo` · Status: ship (D13)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CNPJ (Cadastro Nacional da Pessoa Jurídica) é o número da Receita Federal para pessoa jurídica. Tem 14 caracteres: 12 caracteres de base e 2 dígitos verificadores, exibidos como `AA.AAA.AAA/AAAA-DD`. Desde julho de 2026 (FAQ Q4) os 12 caracteres de base podem ser letras maiúsculas `A`-`Z`, além de dígitos. Os 2 dígitos verificadores são sempre dígitos. O CNPJ numérico é um subconjunto: os números existentes mantêm os dígitos e os DVs (FAQ Q15).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `rfb-faq-cnpj-alfa` | Receita Federal, CNPJ Alfanumérico, Dúvidas e Respostas | 1 | Q2 (layout, máscara, mod 11), Q4 (início, julho de 2026), Q14 (valor ASCII, pesos, `11 − (soma mod 11)`, exemplo `12.ABC.345/01DE-35`), Q15 (CNPJ numéricos mantêm os dígitos), Q18 (letras não têm significado de UF ou natureza jurídica), Q23 e Q24 (raiz 1-8 e ordem da filial 9-12 podem ser alfanuméricas; exemplos `12.345.678/000A-08` e `AA345678/0003-29`) | read | Lido por extração de texto (`reports/phase1/rules.md` §2). **Não** traz o mapa dos restos 0 e 1 como regra. O exemplo `AA345678/0003-29` não confere com a própria regra (ver Pontos em aberto 1). A FAQ é publicação da Receita, não ato normativo (ver Pontos em aberto 3) |
| `in-rfb-2229-2024` | IN RFB 2.229/2024 (CNPJ alfanumérico) | 1 | ato inteiro | report | Citada em `dr-a1` como o ato normativo (DOU 16/10/2024). Não lida por nós. Impede o selo `official` até ser lida |
| `dr-a1` | Deep research, seção A1/A2 (CPF e CNPJ) | 2 | `deep-research.txt` linhas 77-90 | read | Pesos, `ord(c) − 48`, o exemplo `00.000.000/E08G-12` (em produção 27/07/2026, emitido 31/07/2026) e a observação `6` ↔ `A` (R13). Os números de `AA.345.678/0003` são cálculo nosso e divergem do texto da FAQ que lemos (Pontos em aberto 1) |

O que as fontes **não** resolvem: o mapa de restos 0 e 1 como regra explícita (R5, R6), o significado dos dígitos nas posições 1-8 e 9-12 além do que dizem Q18, Q23 e Q24, se a filial `0001` é a matriz, e qualquer regra para dígitos todos iguais. Cada um está nos pontos em aberto abaixo.

Citações erradas, não readicionar: `manual-dv-cnpj.pdf` (não encontrado nas páginas de publicação da Receita que alcançamos). O PDF do Serpro (`calculodvcnpjalfanaumerico.pdf`) não tem camada de texto, e a linha de manual de CNPJ do resumo o descreve como impressão em PDF de uma planilha de cálculo de 2022, então nada nele é citado. As referências 1 a 4 do deep research sobre CNPJ se apoiam em blogs e não são Tier 1 (defeitos do relatório, em `summary.md`).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `cnpj.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `cnpj.format` | format | `(value: string, options?) -> string` | nenhuma | `invalid_input` |
| `cnpj.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cnpj.generate` | generate | `(options?) -> string` | `formatted: bool = false` | nenhum |
| `cnpj.getInfo` | inspect | `(value: string) -> { root: string, branch: string, checkDigits: string }` (proposta, ver Pontos em aberto 6) | nenhuma | `invalid_input`, `invalid_check_digit` |

## Normalização

- Valem C-NORM-1 a C-NORM-4, C-NORM-7 e C-NORM-8.
- Separadores (C-NORM-3): `.`, `/`, `-`, espaço ASCII.
- Alfabeto: as posições 1-12 recebem `0`-`9` e `A`-`Z` (ASCII 48-57 e 65-90). As posições 13-14 recebem só `0`-`9`.
- Caixa (C-NORM-5, D13): só maiúsculas. `a`-`z` são inválidos em qualquer posição, inclusive nas posições 1-12.
- Tamanho: exatamente 14 depois da normalização. Sem preenchimento: `"0001"` não é um CNPJ.
- Forma canônica: 14 caracteres, `12ABC34501DE35`.
- Máscara de exibição: `AA.AAA.AAA/AAAA-DD`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cnpj.R1` | Depois da normalização o valor tem 14 caracteres. As posições 1-12 são cada uma `0`-`9` ou `A`-`Z`. As posições 13-14 são `0`-`9` | todas | `rfb-faq-cnpj-alfa` Q2; resumo §2 item 6; D13 | consensus | read |
| `cnpj.R2` | Os separadores são `.`, `/`, `-` e espaço, em qualquer posição e quantidade. Qualquer outro caractere torna o valor inválido | todas | C-NORM-3 | convention | n/a |
| `cnpj.R3` | As letras são só maiúsculas. `a`-`z` tornam o valor inválido, em qualquer posição | todas | `rfb-faq-cnpj-alfa` Q2 ("letras maiúsculas"); D13; C-NORM-5 | consensus | read |
| `cnpj.R4` | Valor do caractere: um dígito vale o próprio número (0-9). Uma letra vale o código ASCII menos 48 (`A` = 17 … `Z` = 42) | isValid, generate, getInfo | `rfb-faq-cnpj-alfa` Q14 | consensus | read |
| `cnpj.R5` | DV1 (posição 13): pesos 5,4,3,2,9,8,7,6,5,4,3,2 nas posições 1-12; s1 = Σ(valor × peso); r1 = s1 mod 11; DV1 = mapa(r1) da tabela de restos abaixo | isValid, generate, getInfo | `rfb-faq-cnpj-alfa` Q14 (pesos, `11 − (soma mod 11)`); restos 0 e 1: Pontos em aberto 2 | consensus | read (r = 0: não confirmado) |
| `cnpj.R6` | DV2 (posição 14): pesos 6,5,4,3,2,9,8,7,6,5,4,3,2 nas posições 1-13 (com o DV1); s2 = Σ; r2 = s2 mod 11; DV2 = mapa(r2) da tabela de restos abaixo | isValid, generate, getInfo | `rfb-faq-cnpj-alfa` Q14 | consensus | read (r = 0: não confirmado) |
| `cnpj.R7` | Um valor é válido quando valem R1, R3, R5 e R6 (R2 roda na normalização; R4 dá os valores usados por R5 e R6). Só forma e dígitos verificadores; não há teste de UF, data ou filial | isValid | C-SIG-1, C-SIG-2; R1-R6 | consensus | read |
| `cnpj.R8` | Quando as posições 1-12 são todas dígitos, R4 a R6 dão os dígitos verificadores do CNPJ numérico. Os CNPJ numéricos mantêm os dígitos e os DVs | todas | `rfb-faq-cnpj-alfa` Q14, Q15 | consensus | read |
| `cnpj.R9` | `format` devolve `AA.AAA.AAA/AAAA-DD` para um valor que cumpre R1 e R2. Não confere R5 e R6 (C-SIG-2) | format | `rfb-faq-cnpj-alfa` Q2 (máscara); C-SIG-2 | consensus | read |
| `cnpj.R10` | `parse` devolve a forma canônica de um valor que cumpre R1 e R2. Não confere R5 e R6 | parse | C-SIG-2, C-NORM-6 | convention | n/a |
| `cnpj.R11` | `generate` devolve um valor que cumpre R1, R3, R5 e R6, na forma canônica salvo `formatted: true`. Só para teste: um CNPJ gerado pode pertencer a uma empresa real. A distribuição das posições 1-12 está em aberto (Pontos em aberto 7) | generate | C-SIG-5, DEC-6 | convention | n/a |
| `cnpj.R12` | `getInfo` separa um valor válido em `root` (posições 1-8), `branch` (posições 9-12) e `checkDigits` (posições 13-14). Raiz e ordem podem ter letras. O resultado não tem campo de UF nem de natureza jurídica | getInfo | `rfb-faq-cnpj-alfa` Q18, Q23, Q24; C-SIG-6 | consensus | read |
| `cnpj.R13` | Limite conhecido: um `6` e um `A` na mesma posição 1-12 dão o mesmo DV1 e o mesmo DV2, porque os dois valores diferem de 11 e cada peso vezes 11 é 0 mod 11. A conferência dos DVs não distingue os dois | docs, isValid | `dr-a1` (enunciado para a posição 1); aritmética de R4-R6, conferida por script | consensus | report |

Mapa de restos de R5 e R6, completo (resumo, impacto de contrato 3, sem mapa padrão):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 (não confirmado) | 0 (exemplo da FAQ, Q23/Q24) | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Leitura do mapa. Para r = 2 a 10, a fórmula da FAQ Q14 `11 − (soma mod 11)` dá um dígito. Para r = 0 e r = 1, essa fórmula daria 11 ou 10, que não são dígitos, então a FAQ deve usar outro valor. O exemplo da FAQ `12.345.678/000A-08` mostra que r1 = 1 dá 0. Nenhuma fonte que lemos mostra r = 0. O único valor que podemos dar é 0, e ele fica não confirmado (Pontos em aberto 2).

Exemplo trabalhado (`12.ABC.345/01DE-35`, FAQ Q14):

- Valores: `1`=1, `2`=2, `A`=17, `B`=18, `C`=19, `3`=3, `4`=4, `5`=5, `0`=0, `1`=1, `D`=20, `E`=21.
- R5: 1·5 + 2·4 + 17·3 + 18·2 + 19·9 + 3·8 + 4·7 + 5·6 + 0·5 + 1·4 + 20·3 + 21·2 = 459. r1 = 459 mod 11 = 8. DV1 = 11 − 8 = 3.
- R6: 1·6 + 2·5 + 17·4 + 18·3 + 19·2 + 3·9 + 4·8 + 5·7 + 0·6 + 1·5 + 20·4 + 21·3 + 3·2 = 424. r2 = 424 mod 11 = 6. DV2 = 11 − 6 = 5.
- Os dígitos `35` conferem: válido.

Exemplo no ramo r = 10 (`11.222.333/0001-81`, numérico, derivado):

- R5: s1 = 102, r1 = 3, DV1 = 8.
- R6: s2 = 120, r2 = 10, DV2 = 11 − 10 = 1. Os dígitos `81` conferem: válido.

Exemplo no ramo r = 1 (`12.345.678/000A-08`, FAQ Q23/Q24):

- R5: s1 = 254, r1 = 1, DV1 = 0 (linha r = 1 do mapa).
- R6: s2 = 267, r2 = 3, DV2 = 8. Os dígitos `08` conferem: válido.

## Casos de borda

- `""` e `"   "`: `isValid` falso; `format` e `parse` geram `invalid_input` (R1). Convenção.
- `"12.ABC.345/01DE-35"`, `"12ABC34501DE35"`, `" 12.ABC.345/01DE-35 "`, `"12ABC.34501DE35"`: todos normalizam para `12ABC34501DE35`, válidos (R2). Convenção.
- `"12/ABC/345-01DE35"`: separadores valem em qualquer posição, então válido. `"12_ABC_345"`: `_` não é separador, inválido (R2).
- `"12abc34501de35"` (minúsculas): inválido (R3), mesmo que os DVs batessem. Convenção (D13).
- `"１２ABC34501DE35"` (dígito de largura cheia) ou dígitos árabe-indianos: inválidos (C-NORM-4).
- `"12ABC34501DE3"` (13 caracteres) ou `"12ABC34501DE350"` (15): inválidos (R1). Sem preenchimento, sem corte.
- `"12ABC34501DEA5"`: letra em posição de dígito verificador, inválido (R1).
- `"00.000.000/0001-91"`: zeros à esquerda contam. Válido (R5, R6, derivado). Zeros à esquerda importam (C-NORM-1).
- Um número passado como número a uma API de linguagem dinâmica: `isValid` falso, os outros `invalid_input` (C-NORM-1).
- `"11222333000181"`: numérico, válido (R8). `"11222333000182"`: DV2 errado, inválido (R6).
- `"40000000000106"`: o DV1 usa r = 0, então depende da linha não confirmada (R5). Não usar como vetor até confirmar.
- Dígitos todos iguais, por exemplo `"000000000000"` (DV `00`) e `"111111111111"` (DV `80`): passam em R5 e R6 pela aritmética. Nenhuma fonte traz regra para CNPJ. Fica em aberto (Pontos em aberto 4).
- `"61222333000150"` e `"A1222333000150"`: ambos válidos, mesmos dígitos verificadores (R13).
- Valor com mais de 256 caracteres: `isValid` falso sem mais trabalho (C-NORM-8).
- `"12ABC34501DE35"` sem `formatted`: `generate` e `parse` usam a forma canônica.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `12.ABC.345/01DE-35` | isValid | true | R1-R7 | official | `rfb-faq-cnpj-alfa` Q14 (somas 459, 424). Lido do texto da FAQ em `rules.md` §2, não relido nesta passagem |
| `12.345.678/000A-08` | isValid | true | R1-R7 (r1 = 1 → 0) | official | `rfb-faq-cnpj-alfa` Q23/Q24 (lido em `rules.md` §2) |
| `00.000.000/E08G-12` | isValid | true | R5 (r1 = 10 → 1), R6 | secondary | `dr-a1`, resumo D13: CNPJ real, emitido em 31/07/2026. Não conferido com fonte Tier 1 |
| `11.222.333/0001-81` | isValid | true | R8, R5 (r1 = 3), R6 (r2 = 10) | derived | calculado de R5, R6 |
| `AA.345.678/0003-86` | isValid | true | R1-R7 | derived | calculado de R5, R6 (s1 = 366, r1 = 3 → 8; s2 = 412, r2 = 5 → 6). Não marcado como official: o texto da FAQ que lemos traz `29` (Pontos em aberto 1) |
| `12ABC34501DE35` | parse | `12ABC34501DE35` | R10 | convention | C-NORM-6 |
| `12.ABC.345/01DE-35` | format | `12.ABC.345/01DE-35` | R9 | derived | máscara |
| `12ABC34501DE` (12 caracteres) | format | erro `invalid_input` | R1 | convention | C-NORM-7 |
| `12abc34501de35` | isValid | false | R3 | convention | D13, C-NORM-5 |
| `12ABC34501DE3` | isValid | false | R1 | convention | C-NORM-7 |
| `12ABC34501DEA5` | isValid | false | R1 | convention | letra em posição de dígito verificador |
| `12.ABC.345/01DE-36` | isValid | false | R6 | derived | DV2 tem de ser 5 |
| `12ABC34501DE35` | getInfo | `{ root: "12ABC345", branch: "01DE", checkDigits: "35" }` | R12 | derived | só separação; o formato é proposta (Pontos em aberto 6) |
| `12ABC34501DE36` | getInfo | erro `invalid_check_digit` | C-SIG-6 | convention | n/a |
| `61.222.333/0001-50` e `A1.222.333/0001-50` | isValid | true / true | R13 | derived | calculado de R5, R6 (ambos DV1 = 5, DV2 = 0, r2 = 1 → 0) |
| `40.000.000/0001-06` | isValid | true | R5 (r1 = 0) | derived | depende da linha r = 0 não confirmada. Não usar como vetor até confirmar |
| `00.000.000/0001-91` | isValid | true | R5, R6 (zeros à esquerda) | derived | calculado de R5, R6 |
| valor gerado | generate | 14 caracteres, `isValid` true | R11 | model | propriedade (oráculo), sem vetor fixo |
| `{formatted: true}` | generate | casa com `^[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}/[0-9A-Z]{4}-[0-9]{2}$` e `isValid` true | R11, R9 | model | propriedade |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **Exemplo da FAQ `AA345678/0003-29` (Q23/Q24).** O texto da FAQ lido em `rules.md` §2 traz `29`. A regra dá `86` (s1 = 366, r1 = 3 → 8; s2 = 412, r2 = 5 → 6). O `summary.md` D13 diz o contrário: a FAQ traz `86` e a nota anterior de `-29` "estava errada". Os dois relatórios divergem sobre o texto impresso. Em 2026-12-20 a cópia salva da FAQ veio como PDF só com imagem, sem camada de texto, e não há OCR aqui, então não deu para resolver. Até alguém ler a página impressa: não usar `AA.345.678/0003-86` como vetor `official`, e não usar o `-29` da FAQ como teste. Pietro (ou alguém com OCR) precisa conferir o PDF.
2. **Mapa dos restos 0 e 1 (R5, R6).** O resto 1 → 0 só aparece no exemplo da FAQ `12.345.678/000A-08`. O resto 0 → 0 não aparece em nenhuma fonte. Os dois impedem o selo `official`. O texto da IN RFB 2.229/2024 ou o manual da Receita deve trazer o mapa. O resumo §7 item 6 pede o mesmo.
3. **Rótulo de proveniência.** A FAQ é Tier 1, mas é perguntas e respostas, não ato normativo. O ato normativo é a IN RFB 2.229/2024, que temos só pelo relatório. O catálogo mantém `consensus`. Pietro: decidir se a FAQ conta como `official` para R1-R4, ou esperar a IN.
4. **Dígitos todos iguais.** Nenhuma fonte traz regra para CNPJ. A regra R5 do CPF vem do relatório e não se aplica ao CNPJ. A aritmética aceita `000000000000` e `111111111111`. Pietro: aceitar por convenção (sem regra), ou rejeitar por convenção, como o CPF R5. Não entra como regra até decidir.
5. **Filial `0001` é a matriz.** Nenhuma fonte que temos diz isso. Não confirmado. `getInfo` não devolve sinal de matriz até uma fonte dizer.
6. **Formato de retorno de `getInfo`.** Só as posições são citadas (Q23/Q24). `{ root, branch, checkDigits }` é proposta, não formato citado. Pietro: confirmar os nomes dos campos. O significado dos dígitos de raiz e de filial além da FAQ não é afirmado aqui.
7. **Distribuição de `generate`.** Opção (a): sortear as posições 1-12 entre os 36 caracteres `0`-`9` e `A`-`Z`. Opção (b): só dígitos. As duas passam em `isValid`. Recomendamos (a), porque é a regra atual e um gerador só com dígitos nunca testaria letras. Nenhuma opção entra na v1 (C-SIG-5, DEC-6). Pietro: escolher.
8. **Minúsculas (D13).** D13 e C-NORM-5 mandam rejeitar, não normalizar. O relatório deixou "normalizar ou rejeitar" em aberto. Este texto segue D13 (rejeitar). Pietro: confirmar (DEC-13).
9. **Data de início.** A FAQ Q4 diz "a partir de Julho de 2026". A entrada em produção em 27/07/2026 e a primeira emissão em 31/07/2026 vêm só do relatório (`dr-a1`). `isValid` não confere data (R7). Pietro: confirmar que letras valem em qualquer data, ou dizer qual trava de data incluir.
10. **NT Conjunta 2025.001 (`nfe-ntcj-2025-001`)** consta no catálogo para `nfeKey`. O corpo não foi lido (`sources.json`), então nada aqui depende dela.
