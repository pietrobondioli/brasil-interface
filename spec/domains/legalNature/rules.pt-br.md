# Códigos de natureza jurídica (`legalNature`)

> Proveniência: **official** · Status da fonte: **read** · Família: `legal-and-registries` · Catálogo: `legalNature.isValid`, `legalNature.getDescription`, `legalNature.list` (doc de comportamento agora); `legalNature.format`, `legalNature.generate`, `legalNature.get`, `legalNature.listByCategory`, `legalNature.parse` (fase posterior) · Status: ship (dados ainda não lidos)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A Tabela de Natureza Jurídica do CONCLA/IBGE (2021). É uma lista de códigos, cada um com uma descrição. O catálogo põe os dados no pacote `data.classifications`, que também tem as tabelas de CNAE e CBO. Os relatórios que temos não trazem a tabela: os códigos e as descrições têm de vir do PDF do CONCLA 2021.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `concla-natureza-juridica` | Tabela de Natureza Jurídica 2021, IBGE/CONCLA | 1 | PDF `CONCLA-TNJ2021-EstruturaDetalhada.pdf` (sources-3 #37) | read | Utilizável: estrutura oficial legível (395 trechos de texto). É a única fonte da tabela. Ainda não foi lido em dados. A data de publicação não está na linha do relatório (C-VER-3). |
| `dr-partd` (proposta) | Deep research, Parte D, linha CONCLA | 2 | `deep-research.txt` linhas 1225-1240 | read | Traz "92 códigos vigentes em 5 grupos". Contagem de Tier 2, não conferida. Não usada como dado. Não está em `sources.json`: incluir. |

Não usadas, com o motivo:

- sources-3 #35 e #36 (páginas do CONCLA, `correspondencias` e `natjur-estrutura/natureza-juridica-2021`): HTTP 403, desafio do Cloudflare. Proteção contra robôs, não link morto. Não contornado.
- sources-3 #38 (`correspTNJ1995-2002-2003.xls`): baixado, não lido. Cobre correspondências de anos anteriores, não a tabela de 2021.
- sources-3 #39 (`correspTNJ2003(1`): URL malformada no relatório. Não usada.

O que as fontes **não** resolvem: os códigos, o formato deles, as descrições, a quantidade de registros do PDF de 2021 e se 2021 é a versão atual (pontos em aberto 1 a 3 e 6).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `legalNature.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `legalNature.getDescription` | lookup | `(key: string) -> Record \| none` (o registro traz a descrição) | nenhuma | `invalid_input` para chave malformada. `none` para código bem formado que não está na tabela (C-NULL-1) |
| `legalNature.list` | list | `(filter?, options?) -> Record[]` | filtro: nenhum informado (ponto em aberto 4) | lista vazia só quando um filtro não casa nada |
| `legalNature.format` | format | `(value: string) -> string` | nenhuma informada | Fase posterior |
| `legalNature.generate` | generate | `(options?) -> string` | nenhuma informada | Fase posterior |
| `legalNature.get` | lookup | `(key: string) -> Record \| none` | nenhuma informada | Fase posterior |
| `legalNature.listByCategory` | list | `(filter, options?) -> Record[]` | nenhuma informada | Fase posterior |
| `legalNature.parse` | parse | `(value: string) -> string` | nenhuma informada | Fase posterior |

As assinaturas das funções de fase posterior vêm só do tipo do catálogo. As regras delas não estão aqui.

## Normalização

- Vale C-NORM-1: códigos são strings. Um número passado como código dá `invalid_input` (lookup) ou `false` (`isValid`) em linguagens dinâmicas.
- Vale C-NORM-2: remover espaços do começo e do fim.
- Separadores, alfabeto, caixa, tamanho, zeros à esquerda e forma canônica: **não confirmado** (R7). Não dá para escrever antes de ler o PDF.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `legalNature.R1` | A tabela é a Tabela de Natureza Jurídica 2021 do CONCLA. É a única fonte de códigos e descrições, para todas as funções | todas | `concla-natureza-juridica` (sources-3 #37) | official | read |
| `legalNature.R2` | Os dados saem do PDF de 2021, em `data.classifications` (linhas de natureza jurídica). Um registro por código do PDF. Nenhum código ou descrição é digitado à mão. A versão dos dados é a data de publicação do PDF (C-VER-3), ainda não informada | todas | `concla-natureza-juridica`; catálogo `data.classifications` | official | read (tabela não lida em dados) |
| `legalNature.R3` | `isValid(value)` dá `true` quando o valor, depois do R6, é igual a um código da tabela. Senão dá `false`. Nunca lança erro por causa do valor | isValid | `concla-natureza-juridica`; C-SIG-1 | official | read |
| `legalNature.R4` | `getDescription(key)` devolve o registro de um código da tabela. Código bem formado que não está na tabela dá `none`. Chave vazia, não string ou malformada dá `invalid_input` | getDescription | `concla-natureza-juridica`; C-NULL-1, C-ERR-1 | convention | read |
| `legalNature.R5` | `list()` devolve todos os registros da tabela, um por código, na ordem do PDF. Uma lista vazia nunca sai para a tabela completa. Um filtro, se houver, está em aberto (ponto em aberto 4) | list | `concla-natureza-juridica`; C-NULL-2 | convention | read |
| `legalNature.R6` | Normalização: o valor é uma string, e espaços do começo e do fim saem (C-NORM-1, C-NORM-2). Nada mais sai até o R7 ser lido | todas | C-NORM-1, C-NORM-2 | convention | - |
| `legalNature.R7` | Formato do código: tamanho, dígitos ou letras, zeros à esquerda, separadores e caixa. Nenhum relatório que temos informa | todas | nenhuma | nenhuma | não confirmado |

## Casos de borda

- `""`: `isValid` false (R3). `getDescription` lança `invalid_input` (R4). Convenção.
- `"  "` (só espaços): igual a `""` depois do trim (R6). Convenção.
- Um código do PDF com espaços em volta: mesmo resultado do código puro (R6). Dado pendente.
- Código bem formado que não está no PDF: `isValid` false, `getDescription` `none` (R3, R4, C-NULL-1). O exemplo espera o R7.
- Número como valor em linguagem dinâmica: `isValid` false, `getDescription` `invalid_input` (C-NORM-1).
- Código que muda só na caixa, se os códigos tiverem letras: decidido pelo R7 (não confirmado).

## Exemplos

Nenhum relatório traz um código ou uma descrição de natureza jurídica. Todo exemplo que precisa de um código real está **com dado pendente**: preencher a partir do PDF de 2021 e então marcar o tipo de caso como `official`. Nenhum código ou descrição é inventado aqui.

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `""` | isValid | false | R3 | convention | C-SIG-1 |
| `""` | getDescription | erro `invalid_input` | R4 | convention | C-NULL-1 |
| sem filtro | list | todos os registros da tabela do PDF de 2021; contagem do PDF | R5 | dado pendente (official quando o PDF for lido) | `concla-natureza-juridica` |
| um código impresso no PDF | isValid | true | R3, R6 | dado pendente | `concla-natureza-juridica` |
| o mesmo código com espaços em volta | isValid | true | R3, R6 | dado pendente | `concla-natureza-juridica` |
| o mesmo código | getDescription | a descrição impressa no PDF | R2, R4 | dado pendente | `concla-natureza-juridica` |
| código bem formado que não está no PDF | isValid | false | R3, R7 | dado pendente (escolher depois do R7) | C-NULL-1 |
| código bem formado que não está no PDF | getDescription | `none` | R4, R7 | dado pendente (escolher depois do R7) | C-NULL-1 |

## Pontos em aberto

1. **Formato do código (R7).** Tamanho, dígitos ou letras, zeros à esquerda, separadores e caixa não estão em nenhum relatório. Ler no PDF. Até lá R3 e R4 não podem ser testados com chaves preenchidas, em minúsculas ou malformadas, e todo exemplo com código real espera.
2. **Campos do registro.** O PDF traz códigos e descrições. Não está dito se ele também tem grupos, níveis ou códigos-pai, nem quais viram campos do registro (C-NAME-5). Pietro decide a forma do registro depois de ler o PDF.
3. **Contagem e versão dos dados.** O deep research diz "92 códigos vigentes em 5 grupos" (Tier 2, Parte D). É uma contagem secundária e não está conferida. Vale a contagem do PDF. A versão dos dados (C-VER-3) precisa da data de publicação do PDF, que não está na linha do relatório.
4. **Filtro em `list`.** O catálogo não dá filtro para `list`. `listByCategory` (fase posterior) é o que filtra. Confirmar que `list` não tem filtro. Se tiver, o R5 muda.
5. **Alcance do PDF.** `sources-3` diz que o PDF de 2021 é utilizável, mas não diz que foi lido em dados. Os outros arquivos do CONCLA (35 a 39) estão bloqueados, malformados ou não são necessários para 2021. Não contornar o desafio do Cloudflare (como registra sources-3 #35: "Not bypassed").
6. **Versão em vigor.** Nenhum relatório conferiu se uma revisão posterior do CONCLA substituiu a tabela de 2021. Confirmar que 2021 é a atual antes de liberar os dados.
