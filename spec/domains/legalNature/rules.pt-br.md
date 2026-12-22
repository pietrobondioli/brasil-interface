# Códigos de natureza jurídica (`legalNature`)

> Catálogo (gerado, não editar): família `legal-and-registries` · `legalNature.format` (pendente), `legalNature.generate` (pendente), `legalNature.get` (pendente), `legalNature.getDescription` (pendente), `legalNature.isValid` (pendente), `legalNature.list` (pendente), `legalNature.listByCategory` (pendente), `legalNature.parse` (pendente)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A Tabela de Natureza Jurídica do CONCLA/IBGE (2021). É uma lista de códigos, cada um com uma descrição. O catálogo põe os dados na tabela `data.classifications`, que também tem as tabelas de CNAE e CBO. Nenhuma fonte que temos reproduz a tabela: os códigos e as descrições têm de vir do PDF do CONCLA 2021.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `concla-natureza-juridica` | Tabela de Natureza Jurídica 2021, IBGE/CONCLA | 1 | PDF `CONCLA-TNJ2021-EstruturaDetalhada.pdf` | read | Utilizável: estrutura oficial legível (395 trechos de texto). É a única fonte da tabela. Ainda não foi lido em dados. A data de publicação ainda não está registrada (C-VER-3). |
| `dr-partd` | Compilação secundária de pesquisa (dez/2026), Parte D, linha CONCLA | 2 | Parte D, linha CONCLA | read | Traz "92 códigos vigentes em 5 grupos". Contagem de Tier 2, não conferida. Não usada como dado. |

Não usadas, com o motivo:

- As páginas do CONCLA para as correspondências e para a tabela de natureza jurídica de 2021: HTTP 403, desafio do Cloudflare. Proteção contra robôs, não link morto. Não contornado.
- `correspTNJ1995-2002-2003.xls`: baixado, não lido. Cobre correspondências de anos anteriores, não a tabela de 2021.
- `correspTNJ2003(1`: URL malformada nas nossas notas de fonte. Não usada.

O que as fontes **não** resolvem: os códigos, o formato deles, as descrições, a quantidade de registros do PDF de 2021 e se 2021 é a versão atual (pontos em aberto 1 a 3 e 6).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `legalNature.isValid` | predicate · **pendente** | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `legalNature.getDescription` | lookup · **pendente** | `(key: string) -> Record \| none` (o registro traz a descrição) | nenhuma | nenhum: a chave nunca gera erro. `none` para chave malformada ou que não está na tabela (C-NULL-1) |
| `legalNature.list` | list · **pendente** | `(options?) -> list<Record>` | nenhuma (DEC-72: sem filtro genérico; `listByCategory` filtra) | nunca vazia: a tabela tem linhas |
| `legalNature.format` | format · **pendente** | `(value: string) -> string` | nenhuma informada | Sem doc de comportamento ainda |
| `legalNature.generate` | generate · **pendente** | `(options?) -> string` | nenhuma informada | Sem doc de comportamento ainda |
| `legalNature.get` | lookup · **pendente** | `(key: string) -> Record \| none` | nenhuma informada | Sem doc de comportamento ainda |
| `legalNature.listByCategory` | list · **pendente** | `(category, options?) -> Record[]` | nenhuma informada | Sem doc de comportamento ainda |
| `legalNature.parse` | parse · **pendente** | `(value: string) -> string` | nenhuma informada | Sem doc de comportamento ainda |

As assinaturas das funções sem doc de comportamento vêm só do tipo do catálogo. As regras delas ainda não estão escritas aqui.

## Normalização

- Vale C-NORM-1: códigos são strings. Um número passado como código dá `none` (lookup) ou `false` (`isValid`) em linguagens dinâmicas.
- Vale C-NORM-2: remover espaços do começo e do fim.
- Separadores, alfabeto, caixa, tamanho, zeros à esquerda e forma canônica: **não confirmado** (R7). Não dá para escrever antes de ler o PDF.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `legalNature.R1` | A tabela é a Tabela de Natureza Jurídica 2021 do CONCLA. É a única fonte de códigos e descrições, para todas as funções | todas | `concla-natureza-juridica` | official | read |
| `legalNature.R2` | Os dados saem do PDF de 2021, em `data.classifications` (linhas de natureza jurídica). Um registro por código do PDF. Nenhum código ou descrição é digitado à mão. A versão dos dados é a data de publicação do PDF (C-VER-3), ainda não informada | todas | `concla-natureza-juridica`; catálogo `data.classifications` | consensus | read (tabela não lida em dados) |
| `legalNature.R3` | `isValid(value)` dá `true` quando o valor, depois do R6, é igual a um código da tabela. Senão dá `false`. Nunca lança erro por causa do valor | isValid | `concla-natureza-juridica`; C-SIG-1 | official | read |
| `legalNature.R4` | `getDescription(key)` devolve o registro de um código da tabela. Código bem formado que não está na tabela dá `none`. Chave vazia, não string ou malformada também dá `none` | getDescription | `concla-natureza-juridica`; C-NULL-1 | convention | read |
| `legalNature.R5` | `list()` devolve todos os registros da tabela, um por código, na ordem do PDF. Uma lista vazia nunca sai para a tabela completa. Sem filtro (DEC-72) | list | `concla-natureza-juridica`; C-NULL-2 | convention | read |
| `legalNature.R6` | Normalização: o valor é uma string, e espaços do começo e do fim saem (C-NORM-1, C-NORM-2). Nada mais sai até o R7 ser lido | todas | C-NORM-1, C-NORM-2 | convention | - |
| `legalNature.R7` | Formato do código: tamanho, dígitos ou letras, zeros à esquerda, separadores e caixa. Nenhuma fonte que temos informa | todas | nenhuma | nenhuma | não confirmado |

## Casos de borda

- `""`: `isValid` false (R3). `getDescription` dá `none` (R4). Convenção.
- `"  "` (só espaços): igual a `""` depois do trim (R6). Convenção.
- Um código do PDF com espaços em volta: mesmo resultado do código puro (R6). Dado pendente.
- Código bem formado que não está no PDF: `isValid` false, `getDescription` `none` (R3, R4, C-NULL-1). O exemplo espera o R7.
- Número como valor em linguagem dinâmica: `isValid` false, `getDescription` `none` (C-NORM-1, C-NULL-1).
- Código que muda só na caixa, se os códigos tiverem letras: decidido pelo R7 (não confirmado).

## Exemplos

Nenhuma fonte que temos traz um código ou uma descrição de natureza jurídica. Todo exemplo que precisa de um código real está **com dado pendente**: preencher a partir do PDF de 2021 e então marcar o tipo de caso como `official`. Nenhum código ou descrição é inventado aqui.

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `""` | isValid | false | R3 | convention | C-SIG-1 |
| `""` | getDescription | `none` | R4 | convention | C-NULL-1 |
| sem filtro | list | todos os registros da tabela do PDF de 2021; contagem do PDF | R5 | dado pendente (official quando o PDF for lido) | `concla-natureza-juridica` |
| um código impresso no PDF | isValid | true | R3, R6 | dado pendente | `concla-natureza-juridica` |
| o mesmo código com espaços em volta | isValid | true | R3, R6 | dado pendente | `concla-natureza-juridica` |
| o mesmo código | getDescription | a descrição impressa no PDF | R2, R4 | dado pendente | `concla-natureza-juridica` |
| código bem formado que não está no PDF | isValid | false | R3, R7 | dado pendente (escolher depois do R7) | C-NULL-1 |
| código bem formado que não está no PDF | getDescription | `none` | R4, R7 | dado pendente (escolher depois do R7) | C-NULL-1 |

## Pontos em aberto

1. **Formato do código (R7).** Em aberto: qual o tamanho, se são dígitos ou letras, se têm zeros à esquerda, quais separadores e qual a caixa de um código? Nenhuma fonte que temos diz isso. Ler no PDF. Até lá R3 e R4 não podem ser testados com chaves preenchidas, em minúsculas ou malformadas, e todo exemplo com código real espera.
2. **Campos do registro.** Em aberto: o PDF traz também grupos, níveis ou códigos-pai, e quais deles viram campos do registro (C-NAME-5)? Decidir depois de ler o PDF.
3. **Contagem e versão dos dados.** A compilação secundária diz "92 códigos vigentes em 5 grupos" (Tier 2, Parte D). Essa contagem não está conferida, então vale a contagem do PDF. Em aberto: qual é a versão dos dados (C-VER-3)? Ela precisa da data de publicação do PDF, que ainda não está registrada.
4. **Filtro em `list`.** Decidido: `list` não aceita filtro; `listByCategory` é o que filtra (DEC-72).
5. **Alcance do PDF.** Em aberto: o PDF de 2021 já foi lido em dados? Ele é utilizável, mas ainda não se leu dado nenhum dele. Os outros arquivos do CONCLA listados acima estão bloqueados, malformados ou não são necessários para 2021.
6. **Versão em vigor.** Em aberto: 2021 é a revisão atual do CONCLA? Nenhuma fonte que temos checou se uma revisão posterior substituiu a tabela. Confirmar antes de liberar os dados.
7. **Formato do código, visto no texto do PDF (R7).** O texto do PDF traz cada código como três dígitos, um hífen e mais um dígito, por exemplo `101-5 - Órgão Público do Poder Executivo Federal`. O último dígito parece um dígito verificador. Nenhuma fonte que temos diz qual é a forma canônica nem como esse dígito é calculado. Isso bloqueia todas as funções de legalNature, então nenhum contrato foi escrito ainda.
