# CID-10 (`cid10`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `cid10.format` (official, read, ainda sem contrato), `cid10.get` (official, read, ainda sem contrato), `cid10.isValid` (official, read, ainda sem contrato), `cid10.parse` (official, read, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A CID-10 (Classificação Estatística Internacional de Doenças e Problemas Relacionados à Saúde, 10ª revisão) é a lista de códigos de doenças usada pelo SUS, publicada pelo DATASUS. Cada código tem 3 caracteres (uma letra e dois dígitos, para uma categoria) ou 4 caracteres (a categoria, um ponto e um dígito, para uma subcategoria). Este documento segue a edição V2008 do DATASUS. A CID-11 não entra no pacote (DEC-66).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `datasus-cid10` | DATASUS, CID-10, edição V2008: arquivo `CID10CSV.zip`, com `CID-10-SUBCATEGORIAS.CSV` e `CID-10-CATEGORIAS.CSV` | 1 | `CID-10-SUBCATEGORIAS.CSV`, colunas SUBCAT, CLASSIF, RESTRSEXO, CAUSAOBITO, DESCRICAO | read | Lidos os dois CSV arquivados. São 12.451 linhas de código, com 2.045 categorias. O arquivo não traz data de edição. A página índice arquivada é só um mapa do site |

O que a fonte **não** resolve: a data da edição e a relação com as revisões posteriores da OMS. Também não diz se as colunas CLASSIF, RESTRSEXO e CAUSAOBITO entram na validade de um código. Esta versão trata os três só como dados do registro (R7 e DEC-106).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cid10.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `cid10.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cid10.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cid10.get` | lookup | `(value: string) -> Cid10 \| none` | nenhuma | nenhum (retorna `none`) |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-5 e C-NORM-7.
- Separadores (C-NORM-3): o ponto `.` e o espaço ASCII, em qualquer posição.
- Alfabeto: posição 1, uma letra ASCII `A`-`Z` (a letra `U` também entra: os códigos `U04` e `U80` a `U99` estão na lista); posições 2 e 3, dígitos ASCII; posição 4, um dígito ASCII, quando houver.
- Comprimento canônico: 3 ou 4 caracteres depois da normalização.
- Forma canônica: `A000` (4 caracteres, sem ponto) ou `A09` (3 caracteres).
- Máscara de exibição: `A00.0` para 4 caracteres, como nas linhas de `DESCRABREV` do CSV. Para 3 caracteres, sem ponto.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cid10.R1` | Depois da normalização, o valor tem 3 ou 4 caracteres: uma letra ASCII `A`-`Z`, dois dígitos ASCII e, se houver quatro caracteres, um dígito ASCII. Todos os 12.451 códigos do CSV têm essa forma | all | `datasus-cid10` (SUBCAT); C-NORM-4, C-NORM-7 | official | read |
| `cid10.R2` | Os separadores são o ponto e o espaço ASCII, em qualquer posição. Qualquer outro caractere torna o valor inválido | all | C-NORM-3 | convention | n/a |
| `cid10.R3` | Um código é válido quando, depois de R1 e R2, aparece na coluna SUBCAT de `CID-10-SUBCATEGORIAS.CSV`. A lista tem 263 códigos de 3 caracteres (categorias sem subdivisão) e 12.188 de 4 caracteres. Uma categoria com subdivisões não é válida sozinha: `A00` tem `A000`, `A001` e `A009` | isValid | `datasus-cid10` (SUBCAT) | official | read |
| `cid10.R4` | `format` devolve `AAA.D` para 4 caracteres e `AAA` para 3, a partir da forma canônica. Não confere R3 (C-SIG-2) | format | `datasus-cid10` (DESCRABREV começa com a forma com ponto); C-SIG-2 | official | read |
| `cid10.R5` | `parse` devolve a forma canônica de um valor que satisfaz R1 e R2. Não confere R3 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |
| `cid10.R6` | `get` devolve o registro da linha do código (R3): a forma canônica, a descrição (DESCRICAO) e as colunas CLASSIF, RESTRSEXO e CAUSAOBITO. Devolve `none` quando R3 não vale (C-NULL-1) | get | `datasus-cid10` (SUBCAT, DESCRICAO e colunas de flag) | official | read |
| `cid10.R7` | CLASSIF, RESTRSEXO e CAUSAOBITO são dados do registro. `isValid` não os usa: a função não recebe sexo (DEC-106) | isValid | `datasus-cid10` (colunas); DEC-106 | convention | n/a |

Exemplo trabalhado de R3 (do CSV, conferido aqui):

- `A00.0` vira `A000` (R2). Está na coluna SUBCAT com a descrição "Cólera devida a Vibrio cholerae 01, biótipo cholerae". Válido.
- `A00` vira `A00`. Não está na coluna SUBCAT: a categoria tem `A000`, `A001` e `A009`. Inválido.
- `A09` vira `A09`. Está na coluna SUBCAT com 3 caracteres: é categoria sem subdivisão. Válido.

## Casos de borda

- `""` e `"   "`: `isValid` false; `format` e `parse` dão `invalid_input` (R1); `get` dá `none` (C-NULL-1). Convenção.
- `"A00.0"`, `"A000"` e `" a00.0 "`: válidos. Os três dão a forma canônica `A000` (R2, C-NORM-5).
- `"A09"`: válido. Categoria sem subdivisão (R3).
- `"A00"`: inválido (R3). Categoria com subdivisões.
- `"A.00"`: o ponto sai no passo R2, e vira `A00`. Inválido pela mesma razão.
- `"A0000"` (5 caracteres): inválido (R1).
- `"U80"`: inválido (R3), porque tem `U800`, `U801` e `U808`. `"U80.1"` é válido (`U801`).
- `"Z99.9"`: válido. É `Z999` no CSV.
- `"C50.0"`: válido (`C500`, neoplasia maligna do mamilo e aréola).
- `"A0O.0"` (letra `O` no lugar do zero): inválido (C-NORM-4).
- `"1A00"` (dígito no lugar da letra): inválido (R1).
- `"Ａ00.0"` (letra de largura cheia): inválido (C-NORM-4).
- `"B99"`: válido. Categoria sem subdivisão.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `A00.0` | isValid | true | R1 a R3 | official | `datasus-cid10` (SUBCAT, `A000`) |
| `A09` | isValid | true | R3 | official | `datasus-cid10` (SUBCAT, 3 caracteres) |
| `C50.0` | isValid | true | R3 | official | `datasus-cid10` (SUBCAT, `C500`) |
| `U80.1` | isValid | true | R3 | official | `datasus-cid10` (SUBCAT, `U801`) |
| `Z99.9` | isValid | true | R3 | official | `datasus-cid10` (SUBCAT, `Z999`) |
| `A00` | isValid | false | R3 | derived | categoria com subdivisões |
| `U80` | isValid | false | R3 | derived | categoria com subdivisões |
| `a00.0` | parse | `A000` | R2, R5 | convention | C-NORM-5 |
| `A0000` | isValid | false | R1 | derived | 5 caracteres |
| `A0O.0` | isValid | false | R1 | derived | letra `O` no lugar do zero |
| `A00.0` | get | registro com `A000` e a descrição do CSV | R6 | official | `datasus-cid10` (SUBCAT) |
| `A00` | get | `none` | R6 | derived | sem linha |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **Edição.** O CSV é a edição V2008 do DATASUS e não traz data. A OMS publica revisões. Até uma fonte dizer qual edição vale para o SUS hoje, os códigos são os desta edição. Próximo passo: achar a data ou a nota da edição no próprio DATASUS.
2. **Restrição de sexo e causa de óbito** (DEC-106). `RESTRSEXO` (F ou M) e `CAUSAOBITO` (N) são dados do registro. `isValid` não confere. A recomendação é não conferir.
3. **Significado de CLASSIF** (`*` e `+`). O CSV marca 378 subcategorias com `*` ou `+`, mas não diz o que cada marca significa. O DATASUS tem uma página de uso (`descrcsv.htm`) que pode dizer. Não foi lida para essa parte.
4. **CID-11 fora do pacote** (DEC-66). A CID-11 tem licença CC BY-ND. Não é arquivada nem usada aqui.
