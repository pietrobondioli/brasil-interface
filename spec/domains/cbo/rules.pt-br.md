# Ocupações CBO 2002 (`cbo`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `cbo.format` (pendente), `cbo.get` (em espera, DEC-121), `cbo.isValid` (em espera, DEC-121), `cbo.parse` (official, read, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A CBO 2002 (Classificação Brasileira de Ocupações) dá a cada ocupação um código de seis dígitos. O Ministério do Trabalho e Emprego (MTE) publica a tabela. O CSV arquivado tem 2.694 ocupações. Todo código tem seis dígitos e nenhum se repete. A tabela não imprime separador dentro do código.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `mte-cbo-ocupacao` | MTE, ocupações da CBO 2002 (CSV: CODIGO, TITULO) | 1 | linhas do CSV (2.694), coluna CODIGO | read | Obtida em 2026-12-22 na página de downloads do MTE. Codificação latin-1. O arquivo não traz data nem versão |
| `mte-cbo` | MTE, página de downloads da CBO | 1 | rodapé da página | read | Rodapé: conteúdo sob Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada (CC BY-ND 3.0). As datas de "última atualização" da página estão vazias |

Dados: licença CC BY-ND 3.0 pelo rodapé do site. Não se admitem derivações, então a tabela fica em espera (DEC-121). Versão: CBO 2002, nome próprio da tabela. dataVersion: CBO 2002, com a data da coleta 2026-12-22, porque nenhuma data de publicação é declarada (DEC-132).

O que as fontes não resolvem: a máscara de exibição (nenhuma fonte arquivada imprime `NNNN-NN`, DEC-122); o ato legal que aprova a CBO 2002 (não lido aqui); e a tabela de famílias de quatro dígitos, que estas regras não usam.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cbo.format` | format | `(value: string) -> string` | nenhuma | **pendente** (DEC-122): sem fonte de máscara |
| `cbo.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cbo.get` | lookup | `(value: string) -> record or none` | nenhuma | **em espera (DEC-121)**: não entregue até a licença ser decidida |
| `cbo.isValid` | predicate | `(value: string) -> bool` | nenhuma | **em espera (DEC-121)**: não entregue até a licença ser decidida |

## Normalização

- Aplicam-se C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-7.
- Separadores (C-NORM-3): nenhum dentro do código (DEC-122). Espaços no início e no fim são retirados. Hífen, ponto ou espaço interno são inválidos.
- Forma canônica: seis dígitos ASCII, por exemplo `010105`.
- Máscara de exibição: nenhuma ainda. `format` fica pendente até uma fonte dar uma.

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cbo.R1` | Um código CBO 2002 tem seis dígitos. Todas as 2.694 linhas da tabela têm seis dígitos, e nenhuma se repete | parse, format | `mte-cbo-ocupacao`, coluna CODIGO | official | read |
| `cbo.R2` | `parse` aceita só os seis dígitos. Hífen, ponto ou espaço interno são inválidos (DEC-122) | parse | DEC-122 | convention | n/a |
| `cbo.R3` | Um código é válido quando é um dos 2.694 códigos da tabela (pertinência). Em espera junto com a tabela (DEC-121) | get, isValid | `mte-cbo-ocupacao`, coluna CODIGO | official | read |

## Casos de borda

- `""` e `"   "`: `parse` lança `invalid_input` (R1).
- `"  010105 "`: válido depois de retirar os espaços (C-NORM-3). `parse` devolve `010105`.
- `"01010"` (cinco dígitos) e `"0101050"` (sete): `parse` lança `invalid_input` (R1).
- `"0101-05"` e `"010 105"`: `parse` lança `invalid_input` (R2).
- Letras ou dígitos de largura total: `parse` lança `invalid_input`.
- `"010106"`: não é linha da tabela (R3). Em espera, então ainda não há resposta.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `010105` | parse | `010105` | R1, R2 | official | `mte-cbo-ocupacao`, primeira linha (Oficial general da aeronáutica) |
| `01010` | parse | `invalid_input` | R1 | derived | cinco dígitos |
| `0101-05` | parse | `invalid_input` | R2 | derived | hífen recusado (DEC-122) |
| `251205` | get | em espera (DEC-121) | R3 | official | a linha `251205` está na tabela (Economista) |
| `010106` | isValid | em espera (DEC-121) | R3 | derived | não é linha da tabela |

## Pontos em aberto

1. **Máscara.** `format` precisa de uma fonte que imprima `NNNN-NN` (DEC-122).
2. **Licença.** A tabela não pode ser entregue até a DEC-121 ser decidida. O rodapé do site diz que não há derivações.
3. **Data.** O CSV não traz data, e a página do MTE deixa vazias as datas de atualização. O dataVersion é a data da coleta até o MTE declarar uma (DEC-132).
4. **Não lidos.** Os livros em PDF do MTE (Livros 1 a 3) e o ato que aprova a CBO 2002.
