# Natureza jurídica (`legalNature`)

> Catálogo (gerado, não editar): família `legal-and-registries` · `legalNature.format` (consensus, read, ainda sem contrato), `legalNature.generate` (consensus, read, ainda sem contrato), `legalNature.get` (consensus, read, ainda sem contrato), `legalNature.getDescription` (consensus, read, ainda sem contrato), `legalNature.isValid` (consensus, read, ainda sem contrato), `legalNature.list` (consensus, read, ainda sem contrato), `legalNature.listByCategory` (consensus, read, ainda sem contrato), `legalNature.parse` (consensus, read, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O código de natureza jurídica diz que tipo de entidade é uma empresa ou organização. O IBGE e a CONCLA publicam a Tabela de Natureza Jurídica 2021 (TNJ 2021): 92 códigos em cinco categorias. Cada código aparece impresso com três dígitos, um hífen e o último dígito impresso, por exemplo `206-2` (Sociedade Empresária Limitada). A forma canônica são os quatro dígitos, `2062`.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `concla-natureza-juridica` | IBGE/CONCLA, Tabela de Natureza Jurídica 2021, estrutura detalhada | 1 | p. 1-2: códigos e denominações | read | Lida pela camada de texto do PDF. Data de criação nos metadados do PDF: 2022-05-24. O texto não dá fórmula para o último dígito |
| `dr-partd` | Compilação secundária de pesquisa (dez. 2026), parte D, entrada CONCLA | 2 | parte D, entrada CONCLA | read | Diz "92 códigos vigentes em 5 grupos". Nossa contagem do PDF também dá 92. Não usada como dado |

Dados: licença não declarada na cópia arquivada (DEC-133). Versão: TNJ 2021. dataVersion: 2021, o ano que a tabela descreve (DEC-132). Obtida em 2026-12-20.

O que a fonte não resolve: a fórmula do último dígito (DEC-119) e qualquer edição posterior da tabela. O texto não dá nome a esse dígito; nesta doc ele é só "último dígito impresso".

Não usadas, com o motivo:

- As páginas web da CONCLA para as correspondências e para a tabela de 2021: HTTP 403, desafio do Cloudflare. Proteção contra robôs, não link morto. Não contornada.
- `correspTNJ1995-2002-2003.xls`: baixada, não lida. Cobre correspondências de anos anteriores, não a tabela de 2021.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `legalNature.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `legalNature.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `legalNature.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `legalNature.generate` | generate | `() -> string` | nenhuma | nenhum |
| `legalNature.get` | lookup | `(value: string) -> record or none` | nenhuma | nenhum (C-NULL-1) |
| `legalNature.getDescription` | lookup | `(value: string) -> string or none` | nenhuma | nenhum (C-NULL-1) |
| `legalNature.list` | list | `() -> list of record` | nenhuma | nenhum |
| `legalNature.listByCategory` | list | `(category: string) -> list of record` | nenhuma | `invalid_argument` para categoria fora de 1 a 5 |

Um registro é `{code, description, category}`: o código canônico de quatro dígitos, a denominação como impressa e o primeiro dígito.

## Normalização

- Aplicam-se C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-7.
- Separadores (C-NORM-3): o hífen e o espaço ASCII, em qualquer posição (DEC-119). Qualquer outro caractere é inválido.
- Forma canônica (C-NORM-6): quatro dígitos ASCII, por exemplo `2062`.
- Máscara de exibição (`format`): `NNN-D`, por exemplo `206-2`, como a TNJ imprime.
- Caixa: não se aplica.

## Regras
O id R7 foi retirado: perguntava o formato do código, que o TNJ responde (quatro dígitos, impressos com hífen; R8). As regras atuais são R1 a R6 e R8 a R14.


| Id da regra | Enunciado | Aplica-se a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `legalNature.R1` | A tabela é a Tabela de Natureza Jurídica 2021 do CONCLA. É a única fonte de códigos e descrições, para todas as funções | todas | `concla-natureza-juridica` | official | read |
| `legalNature.R2` | Os dados saem do PDF de 2021, em `data.classifications` (linhas de natureza jurídica). Um registro por código do PDF. Nenhum código ou descrição é digitado à mão. A versão dos dados é a data de publicação do PDF (C-VER-3), ainda não informada | todas | `concla-natureza-juridica`; catálogo `data.classifications` | consensus | read (tabela não lida em dados) |
| `legalNature.R3` | `isValid(value)` dá `true` quando o valor, depois do R6, é igual a um código da tabela. Senão dá `false`. Nunca lança erro por causa do valor | isValid | `concla-natureza-juridica`; C-SIG-1 | official | read |
| `legalNature.R4` | `getDescription(key)` devolve o registro de um código da tabela. Código bem formado que não está na tabela dá `none`. Chave vazia, não string ou malformada também dá `none` | getDescription | `concla-natureza-juridica`; C-NULL-1 | convention | read |
| `legalNature.R5` | `list()` devolve todos os registros da tabela, um por código, na ordem do PDF. Uma lista vazia nunca sai para a tabela completa. Sem filtro (DEC-72) | list | `concla-natureza-juridica`; C-NULL-2 | convention | read |
| `legalNature.R6` | Normalização: o valor é uma string, e espaços do começo e do fim saem (C-NORM-1, C-NORM-2). Nada mais sai até o R8 ser lido | todas | C-NORM-1, C-NORM-2 | convention | - |
| `legalNature.R8` | Depois da normalização o código tem quatro dígitos. A TNJ imprime cada código como três dígitos, um hífen e um último dígito | todas | `concla-natureza-juridica`, p. 1-2 | official | read |
| `legalNature.R9` | Um código é válido quando é um dos 92 códigos impressos na TNJ, com o último dígito como impresso. Qualquer outro conjunto de quatro dígitos não é válido | isValid, get, getDescription, generate, list, listByCategory | `concla-natureza-juridica`, p. 1-2 | official | read |
| `legalNature.R10` | O primeiro dígito é a categoria: 1 Administração Pública; 2 Entidades empresariais; 3 Entidades sem fins lucrativos; 4 Pessoas físicas; 5 Organizações internacionais e outras instituições extraterritoriais | listByCategory | `concla-natureza-juridica`, p. 1-2 (os cinco cabeçalhos) | official | read |
| `legalNature.R11` | Nenhuma fórmula para o último dígito é aplicada. Nenhuma consta do texto arquivado, então vale a pertinência em R9 (DEC-119) | isValid | DEC-119 | convention | n/a |
| `legalNature.R12` | `format` devolve `NNN-D` para quatro dígitos. `parse` devolve os quatro dígitos. Nenhuma consulta a tabela (C-SIG-2) | format, parse | C-SIG-2, C-SIG-3 | convention | n/a |
| `legalNature.R13` | `generate` devolve um código que R9 aceita, então `isValid` da saída é verdadeiro | generate | R9 | convention | n/a |
| `legalNature.R14` | As listas saem ordenadas por código, em ordem crescente (C-NULL-2) | list, listByCategory | C-NULL-2 | convention | n/a |

## Casos de borda

- `""` e `"   "`: `isValid` é `false`. `format` e `parse` lançam `invalid_input` (R8).
- `"206-2"`: válido. O hífen é separador (C-NORM-3). `format` devolve `206-2`; `parse` devolve `2062`.
- `"20 62"` e `"2062 "`: válidos. O espaço é separador em qualquer posição.
- `"206/2"`: inválido. A barra não é separador.
- `"2063"`: `isValid` é `false`. Não é linha da TNJ (R9).
- `"1014"`: `false`, não é linha. `"1015"`: válido, impresso `101-5`.
- `"206"` e `"20620"`: inválidos para `format` e `parse` (R8). `isValid` é `false`.
- Dígitos de largura total (`２０６２`): inválidos (C-NORM-4).
- `listByCategory("6")` e `listByCategory("")`: `invalid_argument` (DEC-120, DEC-50).
- Valor com mais de 256 caracteres: `isValid` é `false` antes de qualquer outro trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `206-2` | isValid | true | R8, R9 | official | `concla-natureza-juridica`, p. 1 |
| `2062` | getDescription | `Sociedade Empresária Limitada` | R9 | official | `concla-natureza-juridica`, p. 1 |
| `1015` | get | registro com código `1015`, categoria `1`, denominação `Órgão Público do Poder Executivo Federal` | R9 | official | `concla-natureza-juridica`, p. 1 |
| `2063` | isValid | false | R9 | derived | não é linha da TNJ |
| `2062` | format | `206-2` | R12 | derived | forma canônica para máscara de exibição |
| `5` | listByCategory | três registros: `5010`, `5029`, `5037` | R10, R14 | official | `concla-natureza-juridica`, p. 2 |
| `generate()` | isValid da saída | true | R13 | convention | propriedade: `isValid(generate())` é sempre `true` |

Propriedade (C-SIG-3): para todo `x` em que `parse(x)` tem sucesso, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **Último dígito.** R11: a TNJ imprime o dígito, mas não dá fórmula nem nome. Até uma fonte dar a fórmula, `isValid` só verifica pertinência (DEC-119).
2. **Edição.** Só a edição de 2021 está arquivada. Edições posteriores não foram conferidas (DEC-132).
3. **Argumento de categoria.** `listByCategory` recebe um dígito (DEC-120).
4. **Licença.** A cópia arquivada não declara nenhuma (DEC-133).
