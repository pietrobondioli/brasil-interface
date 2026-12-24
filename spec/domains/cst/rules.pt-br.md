# CST do ICMS (`cst`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `cst.isValid` (official, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CST (Código de Situação Tributária) do ICMS tem 3 dígitos, na forma `ABB`. O primeiro dígito (A) é a origem da mercadoria ou serviço, pela Tabela A. Os dois seguintes (BB) são a tributação pelo ICMS, pela Tabela B. As duas tabelas estão no Anexo I do Convênio s/nº de 15/12/1970. Para o optante do Simples Nacional com CRT 1 ou 4 o documento usa o CSOSN, não o CST (ver `csosn`).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `confaz-cvsn-1970` | Convênio s/nº de 15/12/1970 (consolidado), Anexo I (CST): Nota Explicativa 1, Tabela A e Tabela B, com notas de alteração | 1 | Anexo I, Nota Explicativa 1 ("três dígitos na forma ABB"); Tabela A; Tabela B; notas de alteração dos itens 12, 13, 52, 72 e 74 | read | Lido no texto arquivado, que traz o histórico. O mesmo texto guarda versões antigas da Tabela B e o CST de 2 dígitos. Essas versões não entram. Alterações posteriores ao texto arquivado não foram conferidas |

O que a fonte **não** resolve: se a Tabela B do texto arquivado é a última. A lista de alterações do texto arquivado vai até o Ajuste SINIEF 39/25. Ajustes posteriores não estão no arquivo.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cst.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-7.
- Separadores (C-NORM-3): o espaço ASCII, em qualquer posição: as pontas por C-NORM-2, o meio por C-NORM-3 (DEC-155). Nenhum outro separador.
- Alfabeto: 3 dígitos ASCII. Posição 1 (A), dígito de `0` a `8`. Posições 2 e 3 (BB), dois dígitos de Tabela B.
- Forma canônica: `ABB`, por exemplo `102`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cst.R1` | Depois da normalização, o valor tem 3 dígitos ASCII | isValid | `confaz-cvsn-1970` (Anexo I, Nota Explicativa 1: "três dígitos na forma ABB"); C-NORM-7 | official | read |
| `cst.R2` | Os espaços saem em qualquer posição: os das pontas por C-NORM-2, os do meio do valor por C-NORM-3 (DEC-155). Qualquer outro caractere torna o valor inválido | isValid | C-NORM-3, C-NORM-4 | convention | n/a |
| `cst.R3` | O primeiro dígito (A) é de 0 a 8, pela Tabela A em vigor: 0 nacional, exceto os códigos 3, 4, 5 e 8; 1 estrangeira, importação direta, exceto a do código 6; 2 estrangeira, adquirida no mercado interno, exceto a do código 7; 3 nacional, conteúdo de importação acima de 40% e até 70%; 4 nacional, produzida por processos produtivos básicos; 5 nacional, conteúdo de importação até 40%; 6 estrangeira, importação direta, sem similar nacional, constante em lista da CAMEX; 7 estrangeira, adquirida no mercado interno, sem similar nacional, constante em lista da CAMEX; 8 nacional, conteúdo de importação acima de 70% | isValid | `confaz-cvsn-1970` (Anexo I, Tabela A, redação dada pelo Ajuste SINIEF 15/13 e posteriores) | official | read |
| `cst.R4` | Os dois últimos dígitos (BB) são um dos 15 códigos da Tabela B em vigor: 00, 02, 10, 15, 20, 30, 40, 41, 50, 51, 53, 60, 61, 70, 90. Os códigos 12, 13, 52, 72 e 74 foram revogados pelo Ajuste SINIEF 20/24, a partir de 09.07.24. As cópias "sem efeitos" e o bloco do Ajuste SINIEF 11/19 "sem efeitos" não entram | isValid | `confaz-cvsn-1970` (Anexo I, Tabela B, redação dada pelo Ajuste SINIEF 39/23, efeitos a partir de 01.12.23, e notas de revogação) | official | read |
| `cst.R5` | `isValid` é verdadeiro quando R1 a R4 valem. Não há outra regra de validade para o CST | isValid | conjunção de R1 a R4 | convention | n/a |

Tabela A em vigor (origem; descrições resumidas, o texto completo está no Anexo I):

| A | Descrição resumida |
|---|---|
| 0 | Nacional, exceto as indicadas nos códigos 3, 4, 5 e 8 |
| 1 | Estrangeira, importação direta, exceto a do código 6 |
| 2 | Estrangeira, adquirida no mercado interno, exceto a do código 7 |
| 3 | Nacional, conteúdo de importação acima de 40% e até 70% |
| 4 | Nacional, produção conforme os processos produtivos básicos |
| 5 | Nacional, conteúdo de importação até 40% |
| 6 | Estrangeira, importação direta, sem similar nacional, na lista CAMEX |
| 7 | Estrangeira, adquirida no mercado interno, sem similar nacional, na lista CAMEX |
| 8 | Nacional, conteúdo de importação acima de 70% |

Tabela B em vigor (tributação pelo ICMS; descrições resumidas):

| BB | Descrição resumida |
|---|---|
| 00 | Tributada integralmente |
| 02 | Tributação monofásica própria sobre combustíveis |
| 10 | Tributada com ICMS devido por substituição tributária |
| 15 | Tributação monofásica própria e com responsabilidade pela retenção sobre combustíveis |
| 20 | Tributada com redução de base de cálculo |
| 30 | Isenta ou não tributada com ICMS devido por substituição tributária |
| 40 | Isenta |
| 41 | Não tributada |
| 50 | Suspensão |
| 51 | Diferimento |
| 53 | Tributação monofásica sobre combustíveis com recolhimento diferido |
| 60 | ICMS cobrado anteriormente por substituição tributária ou por antecipação |
| 61 | Tributação monofásica sobre combustíveis cobrada anteriormente |
| 70 | Tributada com redução de base de cálculo e com ICMS devido por substituição tributária |
| 90 | Outras |

## Casos de borda

- `""` e `"   "`: `isValid` false (R1). Convenção.
- `"000"`: válido. A = 0 e BB = 00 (R3, R4).
- `"102"`: válido. A = 1 e BB = 02.
- `"590"`: válido. A = 5 e BB = 90.
- `"500"`: válido como CST (A = 5, BB = 00). O mesmo valor é outro código no CSOSN (`csosn`, 500 = ICMS cobrado anteriormente). Os dois conjuntos não se misturam: o uso depende do CRT do documento.
- `"012"`: inválido. BB = 12 foi revogado (R4).
- `"052"`: inválido. BB = 52 foi revogado (R4).
- `"072"` e `"074"`: inválidos. BB = 72 e 74 foram revogados (R4).
- `"900"`: inválido. A = 9 não existe na Tabela A (R3).
- `"930"`: inválido (R3).
- `"090"`: válido (A = 0, BB = 90).
- `"00"` (2 dígitos): inválido (R1). A forma de 2 dígitos saiu de uso.
- `"0000"` (4 dígitos): inválido (R1). Sem preenchimento, sem corte.
- `"A00"` e `"0A0"`: inválidos (R2).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `000` | isValid | true | R1, R3, R4 | derived | Tabela A `0` e Tabela B `00` |
| `102` | isValid | true | R1, R3, R4 | derived | Tabela A `1` e Tabela B `02` |
| `590` | isValid | true | R1, R3, R4 | derived | Tabela A `5` e Tabela B `90` |
| `012` | isValid | false | R4 | derived | BB `12` revogado pelo Ajuste SINIEF 20/24 |
| `052` | isValid | false | R4 | derived | BB `52` revogado pelo Ajuste SINIEF 20/24 |
| `900` | isValid | false | R3 | derived | A `9` fora da Tabela A |
| `930` | isValid | false | R3 | derived | A `9` fora da Tabela A |
| `00` | isValid | false | R1 | derived | 2 dígitos |

Propriedades (C-SIG-3): `isValid` não tem `format` nem `parse` nesta versão, então não há propriedade de ida e volta a conferir.

## Pontos em aberto

1. **Versão da Tabela B.** O texto arquivado é consolidado e a lista de alterações vai até o Ajuste SINIEF 39/25. Alterações posteriores não foram conferidas. Próximo passo: buscar a consolidação mais nova no CONFAZ e arquivar.
2. **Nota Explicativa 5** (códigos 51 e 52 não se aplicam a operações com origem em SP). Foi revogada pelo Ajuste SINIEF 10/25. Não afeta `isValid`, porque é regra de uso, não de validade.
3. **Regras de uso** (Nota Explicativa 4 e 6, e o CRT). Não entram em `isValid`. Ficam para o documento fiscal.
