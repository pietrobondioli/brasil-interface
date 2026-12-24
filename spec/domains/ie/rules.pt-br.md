# Inscrição estadual (`ie`)

> Catálogo (gerado, não editar): família `ie` · `ie.format` (consensus, read), `ie.generate` (consensus, read), `ie.isValid` (consensus, read), `ie.parse` (consensus, read)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.
>
> Escopo deste documento: só São Paulo (SP). As outras 26 UFs estão pendentes (ver Pontos em aberto).

## O que é

A inscrição estadual (IE) é o cadastro de contribuinte do ICMS. Cada Fisco estadual emite a sua, com formato, tamanho, máscara e regra de dígito próprios. Em SP existem duas formas em uso: a comercial e industrial (12 dígitos, com dois dígitos verificadores nas posições 9 e 12) e a do produtor rural (`P` seguido de 12 dígitos, com um dígito verificador na posição 10, contando o `P` como posição 1).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `sintegra-roteiros-2023` | Roteiro de crítica da inscrição estadual de SP, impressão do portal SINTEGRA (2023-09-13) | 2 (consenso, DEC-59) | SP, item I (formato, alíneas a e b, exemplo) e item II (formato, cálculo, exemplo) | read | Imprime `110.042.490.114` e `P-01100424.3/002`. Tem dois erros de impressão: o passo b do item I diz `(118)`, mas a soma é 125; a última linha do item II traz `P-011000424.3/002`, com um zero a mais. Não é ato: o roteiro não diz de onde vem a regra. |
| `dr-partb` | Compilação secundária de pesquisa (dez. 2026), Parte B (27 UFs) | 2 | Tabela mestre, linha SP; "Resolução das Disputas Prioritárias", trecho SP | read | Repete as regras de SP. Chama SP de Tier 1 (SEFAZ-SP/CADESP), mas não cita nenhum ato. DEC-59 gradua SP como consenso, e este documento segue o DEC-59. |
| `ie-comparison` | Comparação das regras de IE (spike), seções 2 a 4 | 2 | Seção 2, linha SP; seção 4, SP rural | read | Confirma os dois dígitos e o exemplo rural. Mostra que a Portaria CAT 17/2003 (exemplo `P-0462.0001.5/000`) está revogada e não confere com a regra atual. |

O que as fontes **não** resolvem: nenhum ato da SEFAZ-SP foi lido. As CAT 141/2010 e CAT 153/2011 aparecem citadas, mas não lidas (`ie-comparison`, seção 6, item 7). Por isso a regra de SP é `consensus`, e não `official` (C-PROV-1, DEC-59).

Citações erradas, não readicionar: o exemplo rural da Portaria CAT 17/2003 (`P-0462.0001.5/000`). Pela regra atual ele dá DV 1, não 5. Também não usar o passo b do item I com o valor 118.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `ie.isValid` | predicate | `(value: string, uf: uf, options?) -> bool` | `mode: permissive \| strict`, padrão `permissive` (R8) | `invalid_argument` e `unsupported` para a UF (R1); nenhum para o valor (retorna `false`) |
| `ie.format` | format | `(value: string, uf: uf) -> string` | nenhuma | `invalid_input` (forma); `invalid_argument` e `unsupported` para a UF (R1) |
| `ie.parse` | parse | `(value: string, uf: uf) -> string` | nenhuma | `invalid_input` (forma); `invalid_argument` e `unsupported` para a UF (R1) |
| `ie.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (UF ou opção inválida); `unsupported` (UF diferente de SP, R1, R10) |

`uf` é argumento obrigatório (C-SIG-9): sem a UF, a inscrição não tem significado. `format` e `parse` não têm opções, porque aceitam todas as variantes em uso (C-MODE-1).

## Normalização

- Valem C-NORM-1 a C-NORM-5, C-NORM-8 (limite de 256 caracteres), C-NORM-7 (sem preenchimento) e C-NORM-9 (UF).
- Separadores (C-NORM-3): `.`, `-`, `/` e espaço ASCII, em qualquer posição. O conjunto é a união das máscaras de SP: a comercial usa `.`, a rural usa `-`, `.` e `/`. Por isso `110-042-490-114` também é aceita.
- Caixa (C-NORM-5): ASCII `a`-`z` viram maiúsculas antes de qualquer outra checagem. Assim `p` vira `P`.
- Alfabeto: dígitos ASCII `0`-`9`, e a letra `P` só na posição 1 de um valor de 13 caracteres (R2). Qualquer outra letra é inválida.
- Tamanho: 12 (comercial) ou 13 (rural), depois da normalização. Um valor de 12 caracteres com `P` na frente é inválido. Um valor de 13 caracteres sem `P` na frente é inválido.
- Forma canônica (C-NORM-6): `110042490114` (comercial) ou `P011004243002` (rural, `P` + 12 dígitos).
- Máscara de exibição: comercial `ddd.ddd.ddd.ddd` (`110.042.490.114`); rural `P-dddddddd.d/ddd` (`P-01100424.3/002`). No contrato o `P` da máscara rural aparece como `d` (`d-dddddddd.d/ddd`), porque em cada `d` sai o próximo caractere canônico e o `P` precisa consumir um caractere.
- Não existe regra de todos os dígitos iguais para SP (ver Pontos em aberto).

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `ie.R1` | UF (C-NORM-9): duas letras ASCII, sem diferença de caixa, espaços da borda removidos. Código que não está entre os 27, ou valor que não é texto: `invalid_argument`. Os outros 26 códigos: `unsupported` (pendente, ver Pontos em aberto). A UF é checada antes do valor, em todas as funções (C-SIG-12). | `isValid`, `format`, `parse`, `generate` | `C-NORM-9`, `C-SIG-9`, `DEC-70` | convention | n/a |
| `ie.R2` | Forma (SP). Depois da normalização, o valor tem uma de duas formas: (a) comercial ou industrial: 12 dígitos; (b) produtor rural: `P` seguido de 12 dígitos (13 caracteres). Qualquer outro tamanho ou caractere, ou um `P` fora da posição 1, torna o valor inválido. | todas | `sintegra-roteiros-2023`, SP itens I e II (campo Formato); `dr-partb`, Parte B, SP | consensus | read |
| `ie.R3` | DV1 comercial, posição 9 (só 12 caracteres). Pesos 1, 3, 4, 5, 6, 7, 8, 10 nas posições 1 a 8; s1 = soma; r1 = s1 mod 11; DV1 = r1 mod 10 (r1 = 10 dá 0). | `isValid`, `generate` | `sintegra-roteiros-2023`, SP item I, alínea a; `dr-partb`, Parte B, SP; `ie-comparison`, seção 2 | consensus | read |
| `ie.R4` | DV2 comercial, posição 12 (só 12 caracteres). Pesos 3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2 nas posições 1 a 11, com o DV1 na posição 9; s2 = soma; r2 = s2 mod 11; DV2 = r2 mod 10 (r2 = 10 dá 0). | `isValid`, `generate` | `sintegra-roteiros-2023`, SP item I, alínea b; `dr-partb`, Parte B, SP; `ie-comparison`, seção 2 | consensus | read |
| `ie.R5` | DV do produtor rural, posição 10 de 13 (só 13 caracteres). O `P` não tem peso. Pesos 1, 3, 4, 5, 6, 7, 8, 10 nas posições 2 a 9; s = soma; r = s mod 11; DV = r mod 10 (r = 10 dá 0). As posições 11 a 13 não entram no cálculo. | `isValid` | `sintegra-roteiros-2023`, SP item II (cálculo); `dr-partb`, Parte B, SP rural; `ie-comparison`, seção 4 | consensus | read |
| `ie.R6` | Forma canônica (`parse`, `format`): sem separadores e em maiúsculas, 12 dígitos ou `P` + 12 dígitos. `p` minúsculo vira `P` (C-NORM-5). | `format`, `parse` | `C-NORM-5`, `C-NORM-6` | convention | n/a |
| `ie.R7` | Máscara (`format`): comercial `ddd.ddd.ddd.ddd` (`110.042.490.114`); rural `P-dddddddd.d/ddd` (`P-01100424.3/002`). No contrato o `P` é escrito como `d` (`d-dddddddd.d/ddd`), porque cada `d` imprime o próximo caractere e o `P` precisa consumir um. | `format` | `sintegra-roteiros-2023`, exemplos impressos nos itens I e II | consensus | read |
| `ie.R8` | Modo (`mode`, C-MODE-1). Para SP, `permissive` e `strict` dão o mesmo resultado: as duas formas saem no roteiro vigente (itens I e II), então `strict` aceita as duas. Se uma fonte mostrar que a forma rural deixou de ser emitida, `strict` passa a recusá-la: é mudança de regra, com DEC próprio. | `isValid` | C-MODE-1, `DEC-65`, `DEC-59`, `sintegra-roteiros-2023` | convention | n/a |
| `ie.R9` | `format` e `parse` checam só a forma (C-SIG-2). Não conferem DV1, DV2 nem o DV rural. | `format`, `parse` | `C-SIG-2`, `DEC-4` | convention | n/a |
| `ie.R10` | `generate` recebe as opções `uf` (padrão `null`: sem UF, sorteia uma UF com suporte, C-SIG-9, DEC-26; hoje só SP) e `formatted` (padrão `false`). Para `SP` devolve um valor comercial: 8 dígitos-base (posições 1 a 8) sorteados de forma uniforme, depois DV1 na posição 9 (R3), depois as posições 10 e 11 sorteadas de forma uniforme, depois DV2 na posição 12 (R4). O roteiro não diz o que são as posições 10 e 11; elas fazem parte do número e da soma do DV2, então sorteá-las de forma uniforme é escolha nossa. O valor passa em `isValid` nos dois modos. Forma canônica (12 dígitos), salvo `formatted: true`, que dá a máscara de R7. Só a forma comercial é gerada. Outras UFs dão `unsupported` (R1) | generate | R3, R4, R7; C-SIG-5 (dado de teste, pode ser um cadastro real) | convention | n/a |

### Algoritmo, passo a passo

Os três dígitos são calculados sobre o valor canônico, com a mesma regra de resto (sem mapa padrão, DEC-35):

1. Some `dígito × peso` nas posições indicadas (R3, R4 ou R5). A `P` não entra na soma.
2. Calcule `r = s mod 11`.
3. O dígito é o algarismo da direita de `r`, isto é, `r mod 10`. Mapa completo:

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 0 |

No SP, `r = 10` é o único caso especial: dá `0`. Não existe ramo de complemento (`11 − r`) em SP.

Exemplo comercial, `110.042.490.114` (é o exemplo impresso no item I):

- Normalizado: `110042490114`. Dígitos: 1 1 0 0 4 2 4 9 0 1 1 4.
- R3: 1·1 + 1·3 + 0·4 + 0·5 + 4·6 + 2·7 + 4·8 + 9·10 = 1 + 3 + 0 + 0 + 24 + 14 + 32 + 90 = 164. r1 = 164 mod 11 = 10. DV1 = 0. A posição 9 é `0`: confere.
- R4: 1·3 + 1·2 + 0·10 + 0·9 + 4·8 + 2·7 + 4·6 + 9·5 + 0·4 + 1·3 + 1·2 = 125. r2 = 125 mod 11 = 4. DV2 = 4. A posição 12 é `4`: confere.
- O impresso escreve `118` no passo b. Com 118, o resto daria 8, e o DV2 ficaria errado. A soma certa é 125.

Exemplo rural, `P-01100424.3/002` (é o exemplo impresso no item II):

- Normalizado: `P011004243002`. Os oito dígitos da base são `0 1 1 0 0 4 2 4`, o DV é `3` (posição 10) e os três finais são `002`.
- R5: 0·1 + 1·3 + 1·4 + 0·5 + 0·6 + 4·7 + 2·8 + 4·10 = 91. r = 91 mod 11 = 3. DV = 3. Confere.

Exemplo do ramo `r = 10` no rural: `P000000010001`. Os oito dígitos da base são `0 0 0 0 0 0 0 1`, com s = 10 · 1 = 10. r = 10, DV = 0, e o `0` confere com a posição 10.

## Casos de borda

- `""` e `"   "`: `isValid` dá `false`; `format` e `parse` dão `invalid_input` (C-ERR-1). Convenção.
- `"110.042.490.114"`, `"110042490114"`, `" 110042490114 "` e `"110-042-490-114"`: todos normalizam para `110042490114` e são válidos. Separadores e espaços da borda (R2, C-NORM-2, C-NORM-3).
- `"P-01100424.3/002"`, `"p-01100424.3/002"` e `"P011004243002"`: válidos (R5). Minúscula `p` vale só na forma rural, e vira `P`.
- `"011004243002"`: 12 dígitos sem `P`, então é a forma comercial. O DV2 esperado é 7 e o valor tem 2: inválido (R4). Não é uma forma rural sem `P`.
- `"P-01100424.3/999"`: válido. Os três últimos dígitos não entram no cálculo (R5).
- `"110.042.490.11"` (11 dígitos) e `"1100424901140"` (13 dígitos): inválidos pela forma (R2). Sem preenchimento nem corte (C-NORM-7).
- `"P-01100424.3/00"` (P + 11 dígitos): inválido (R2).
- `"110.042.490.11A"` ou qualquer letra fora do `P` inicial: inválido (R2). Maiúscula ou minúscula, tanto faz (C-NORM-5).
- Dígitos de largura total, como `１１０…`: inválidos (C-NORM-4).
- Valor não textual (`null`, número) em linguagem dinâmica: `isValid` dá `false`; `format` e `parse` dão `invalid_input` (C-NORM-1).
- `"000000000000"`: passa em R3 e R4, porque as duas somas dão 0. A regra impressa aceita. Ver Pontos em aberto.
- `"000000010080"`: r1 = 10 e r2 = 10, então DV1 = 0 e DV2 = 0 (R3, R4). Caso dos dois ramos `r = 10`.
- UF: `"sp"` e `" SP "` valem como SP (C-NORM-9). `"XX"` e `"SPX"` dão `invalid_argument`. `"MG"` e as outras 25 UFs dão `unsupported`.
- `mode`: `strict` com SP dá o mesmo resultado que `permissive` (R8). Um valor fora de `permissive`/`strict` dá `invalid_argument` (C-OPT-2). Uma chave de opção desconhecida, como `modo`, dá `invalid_argument` (C-OPT-1).
- Valor com DV errado em `format` ou `parse`: a forma sai normal, porque essas funções não conferem DV (R9).

## Exemplos

Cada linha é um caso em `contract.json`, com o id dele. A coluna "Tipo de caso" segue C-PROV-3. A tabela é gerada a partir dos casos do contrato.

| Caso | Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|---|
| `ie.isValid.0001` | `110.042.490.114`, `SP` | isValid | true | R1, R2, R3, R4 | secondary | `sintegra-roteiros-2023`, SP, item I, exemplo 110.042.490.114 |
| `ie.isValid.0002` | `110042490114`, `SP` | isValid | true | R1, R2, R3, R4 | derived | ie.R3 (cálculo) |
| `ie.isValid.0003` | `P-01100424.3/002`, `SP` | isValid | true | R1, R2, R5 | secondary | `sintegra-roteiros-2023`, SP, item II, exemplo P-01100424.3/002 |
| `ie.isValid.0004` | `p-01100424.3/002`, `SP` | isValid | true | R1, R2, R5 | derived | ie.R5 (cálculo) |
| `ie.isValid.0005` | `P011004243002`, `SP` | isValid | true | R1, R2, R5 | derived | ie.R5 (cálculo) |
| `ie.isValid.0006` | `P-01100424.3/999`, `SP` | isValid | true | R1, R2, R5 | derived | ie.R5 (cálculo) |
| `ie.isValid.0007` | `P000000010001`, `SP` | isValid | true | R1, R2, R5 | derived | ie.R5 (cálculo) |
| `ie.isValid.0008` | `000000010080`, `SP` | isValid | true | R1, R2, R3, R4 | derived | ie.R3 (cálculo) |
| `ie.isValid.0009` | `000000000000`, `SP` | isValid | true | R1, R2, R3, R4 | derived | ie.R3 (cálculo) |
| `ie.isValid.0010` | `110.042.490.115`, `SP` | isValid | false | R1, R2, R4 | derived | ie.R4 (cálculo) |
| `ie.isValid.0011` | `110.042.491.114`, `SP` | isValid | false | R1, R2, R3 | derived | ie.R3 (cálculo) |
| `ie.isValid.0012` | `P-01100424.4/002`, `SP` | isValid | false | R1, R2, R5 | derived | ie.R5 (cálculo) |
| `ie.isValid.0013` | `011004243002`, `SP` | isValid | false | R1, R2, R4 | derived | ie.R4 (cálculo) |
| `ie.isValid.0014` | `110.042.490.11`, `SP` | isValid | false | R1, R2 | derived | ie.R2 (cálculo) |
| `ie.isValid.0015` | `1100424901140`, `SP` | isValid | false | R1, R2 | derived | ie.R2 (cálculo) |
| `ie.isValid.0016` | `P-01100424.3/00`, `SP` | isValid | false | R1, R2 | derived | ie.R2 (cálculo) |
| `ie.isValid.0017` | `110.042.490.11A`, `SP` | isValid | false | R1, R2 | derived | ie.R2 (cálculo) |
| `ie.isValid.0018` | `１１００４２４９０１１４`, `SP` | isValid | false | R1, R2 | convention | C-NORM-4 |
| `ie.isValid.0019` | `""`, `SP` | isValid | false | R2 | convention | C-SIG-1 |
| `ie.isValid.0020` | `   `, `SP` | isValid | false | R2 | convention | C-NORM-2 |
| `ie.isValid.0021` | `null`, `SP` | isValid | false | R2 | convention | C-NORM-1 |
| `ie.isValid.0022` | `110042490114`, `sp` | isValid | true | R1, R2, R3, R4 | convention | C-NORM-9 |
| `ie.isValid.0023` | ` 110042490114 `, `SP` | isValid | true | R2, R3, R4 | convention | C-NORM-2 |
| `ie.isValid.0024` | `110-042-490-114`, `SP` | isValid | true | R2, R3, R4 | convention | C-NORM-3 |
| `ie.isValid.0025` | `110042490114`, `XX` | isValid | `invalid_argument` | R1 | convention | C-NORM-9 |
| `ie.isValid.0026` | `110042490114`, `SPX` | isValid | `invalid_argument` | R1 | convention | C-NORM-9 |
| `ie.isValid.0027` | `110042490114`, `MG` | isValid | `unsupported` | R1 | convention | DEC-70 |
| `ie.isValid.0028` | `110042490114`, `SP`, `mode: strict` | isValid | true | R3, R4, R8 | convention | C-MODE-1 |
| `ie.isValid.0029` | `P011004243002`, `SP`, `mode: strict` | isValid | true | R5, R8 | convention | C-MODE-1 |
| `ie.isValid.0030` | `110042490115`, `SP`, `mode: strict` | isValid | false | R4, R8 | convention | C-MODE-1 |
| `ie.isValid.0031` | `110042490114`, `SP`, `mode: loose` | isValid | `invalid_argument` | R8 | convention | C-OPT-2 |
| `ie.isValid.0032` | `110042490114`, `SP`, `modo: strict` | isValid | `invalid_argument` | R8 | convention | C-OPT-1 |
| `ie.isValid.0033` | 257 × `1`, `XX` | isValid | `invalid_argument` | R1 | convention | C-SIG-12 |
| `ie.isValid.0034` | `null`, `MG` | isValid | `unsupported` | R1 | convention | C-SIG-12 |
| `ie.isValid.0035` | `null`, `XX` | isValid | `invalid_argument` | R1 | convention | C-SIG-12 |
| `ie.format.0001` | `110042490114`, `SP` | format | `110.042.490.114` | R1, R2, R6, R7 | derived | ie.R7 (cálculo) |
| `ie.format.0002` | `110.042.490.114`, `SP` | format | `110.042.490.114` | R1, R2, R6, R7 | convention | C-NORM-3 |
| `ie.format.0003` | `P011004243002`, `SP` | format | `P-01100424.3/002` | R1, R2, R6, R7 | derived | ie.R7 (cálculo) |
| `ie.format.0004` | `p-01100424.3/002`, `SP` | format | `P-01100424.3/002` | R1, R2, R6, R7 | convention | C-NORM-5 |
| `ie.format.0005` | `110042490115`, `SP` | format | `110.042.490.115` | R2, R7, R9 | convention | C-SIG-2 |
| `ie.format.0006` | `11004249011`, `SP` | format | `invalid_input` | R2 | convention | C-SIG-4 |
| `ie.format.0007` | `11004249011A`, `SP` | format | `invalid_input` | R2 | convention | C-NORM-3 |
| `ie.format.0008` | `P-01100424.3/00`, `SP` | format | `invalid_input` | R2 | convention | C-SIG-4 |
| `ie.format.0009` | `""`, `SP` | format | `invalid_input` | R2 | convention | C-ERR-1 |
| `ie.format.0010` | `null`, `SP` | format | `invalid_input` | R2 | convention | C-NORM-1 |
| `ie.format.0011` | `110042490114`, `XX` | format | `invalid_argument` | R1 | convention | C-NORM-9 |
| `ie.format.0012` | `110042490114`, `MG` | format | `unsupported` | R1 | convention | DEC-70 |
| `ie.format.0013` | 257 × `1`, `XX` | format | `invalid_argument` | R1 | convention | C-SIG-12 |
| `ie.format.0014` | `null`, `MG` | format | `unsupported` | R1 | convention | C-SIG-12 |
| `ie.parse.0001` | `110.042.490.114`, `SP` | parse | `110042490114` | R1, R2, R6 | convention | C-NORM-6 |
| `ie.parse.0002` | `P-01100424.3/002`, `SP` | parse | `P011004243002` | R1, R2, R6 | convention | C-NORM-6 |
| `ie.parse.0003` | `p-01100424.3/002`, `SP` | parse | `P011004243002` | R1, R2, R6 | convention | C-NORM-5 |
| `ie.parse.0004` | `110042490115`, `SP` | parse | `110042490115` | R2, R6, R9 | convention | C-SIG-2 |
| `ie.parse.0005` | `11004249011`, `SP` | parse | `invalid_input` | R2 | convention | C-ERR-1 |
| `ie.parse.0006` | `110042490114`, `XX` | parse | `invalid_argument` | R1 | convention | C-NORM-9 |
| `ie.parse.0007` | `110042490114`, `MG` | parse | `unsupported` | R1 | convention | DEC-70 |
| `ie.parse.0008` | `P011004243002`, `SP` | parse | `P011004243002` | R2, R6 | convention | C-NORM-6 |
| `ie.parse.0009` | 257 × `1`, `XX` | parse | `invalid_argument` | R1 | convention | C-SIG-12 |
| `ie.parse.0010` | `null`, `MG` | parse | `unsupported` | R1 | convention | C-SIG-12 |

Propriedades de ida e volta (C-SIG-3), que os casos acima já cobrem para cada entrada: `parse(format(x)) == parse(x)`, e `isValid(x) == isValid(parse(x)) == isValid(format(parse(x)))`. Por exemplo, `ie.format.0003` e `ie.parse.0002` juntos mostram `format(parse("P-01100424.3/002")) = "P-01100424.3/002"`. As propriedades como casos `property` (`formatParseRoundTrip`, `generateIsValid`) precisam de casos de contrato, que esta mudança não acrescenta (item 7).

## Pontos em aberto

1. **Outras 26 UFs: decisão de produto, pending decision DEC-84.** Hoje todas dão `unsupported` (R1). Opções: (a) `unsupported` até cada UF ter a sua regra escrita; (b) aplicar já as regras de consenso de `dr-partb` para as 26 UFs; (c) aceitar qualquer valor de forma nessas UFs, sem DV. Recomendação: (a). A opção (b) não tem ato lido e `ie-comparison` (seção 3) lista divergências entre fontes em várias UFs. A opção (c) daria `true` para números com DV errado, o que C-SIG-1 e DEC-70 não permitem. Os casos com a tag `uf-on-hold` são os que mudam se a decisão mudar.
2. **Número com todos os dígitos zero: pending decision DEC-84.** `000000000000` passa pela regra impressa (R3, R4). DEC-62 não estende a regra de zeros para domínios sem fonte que a diga. Recomendação: deixar a regra impressa valer (o caso `ie.isValid.0009` fixa `true`) até uma fonte da SEFAZ-SP dizer o contrário. Se o produto quiser recusar zeros, é uma regra nova com seu DEC, e o caso muda.
3. **Zero inicial do bloco rural: pending decision DEC-84.** O padrão impresso é `P0MMMSSSS`, com o primeiro dígito da base fixo em 0. A regra aceita os oito dígitos livres, porque o impresso dá um padrão e não uma regra escrita. Recomendação: não exigir o zero até uma fonte escrita dizer isso.
4. **Modo em SP.** `strict` e `permissive` dão o mesmo resultado (R8), porque o roteiro vigente emite as duas formas. A forma rural depende só do roteiro impresso de 2023. Se a CAT 153/2011 (não lida) disser que o cadastro de produtor deixou de ser emitido, R8 muda, com DEC.
5. **Fonte oficial de SP.** A regra de SP é `consensus` (DEC-59). Para virar `official`, é preciso ler um ato da SEFAZ-SP: CAT 141/2010, CAT 153/2011, ou a rotina de consistência da SEFAZ-SP (`portal.fazenda.sp.gov.br/servicos/icms/Paginas/sintegra-rotina-consistencia.aspx`), citada em `ie-comparison` mas sem id em `sources.json`. Este documento não cria o id: ver o relatório do piloto.
6. **Erros de impressão.** O passo b do item I diz `118` (a soma é 125). A última linha do item II diz `P-011000424.3/002`, com um zero a mais. Nenhum dos dois é caso de teste.
7. **`ie.generate` (R10) escrito.** Os casos `property` (todo valor gerado é válido; `formatParseRoundTrip`) entram como casos de contrato numa mudança posterior. Este documento não acrescenta caso de contrato.
8. **Máscara com `d` no lugar de `P`** é uma escolha de formato do contrato (ver R7 e Normalização). A máscara impressa é `P-dddddddd.d/ddd`.
