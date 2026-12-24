# Ocupações CBO 2002 (`cbo`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `cbo.format` (official, read), `cbo.get` (official, read), `cbo.isValid` (official, read), `cbo.parse` (official, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A CBO 2002 (Classificação Brasileira de Ocupações) dá a cada ocupação um código de seis dígitos. O Ministério do Trabalho e Emprego (MTE) publica a tabela, impressa `NNNN-NN` (`6125-10`). O CSV arquivado tem 2.694 ocupações. Todo código tem seis dígitos e nenhum se repete.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `mte-cbo-lista` | MTE, relatório de títulos da CBO 2002 (PDF, 428 páginas, de 22/06/2023) | 1 | coluna `CBO 2002` | read | Lido em 2026-12-22. Imprime os códigos como `NNNN-NN` e a data "Data: 22/06/2023" (dataVersion). Tem os mesmos 2.694 códigos do CSV |
| `mte-cbo-ocupacao` | MTE, ocupações da CBO 2002 (CSV: CODIGO, TITULO) | 1 | linhas do CSV (2.694), coluna CODIGO | read | Obtida em 2026-12-22 na página de downloads do MTE. Codificação latin-1. O arquivo não traz data nem versão. Conjunto de códigos igual ao de `mte-cbo-lista` |
| `mte-cbo` | MTE, página de downloads da CBO | 1 | rodapé da página | read | Rodapé: "Todo o conteúdo deste site está publicado sob a licença Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada" (CC BY-ND 3.0). As datas de "última atualização" da página estão vazias |
| `cc-by-nd-3.0` | Creative Commons Attribution-NoDerivs 3.0 Unported, código legal | 1 | seções 1, 3, 4 | read | Lido em 2026-12-22. Análise abaixo |
| `lei-9610-1998` | Lei 9.610/1998, art. 8 | 1 | incisos IV e V | read | Lida em 2026-12-22 no Planalto. Análise abaixo |

Dados: a tabela inteira, sem mudança e com crédito, em `spec/data/cbo.json` (DEC-121). Licença: CC BY-ND 3.0 pelo rodapé do site (análise abaixo). Crédito e aviso em `spec/data/cbo.NOTICE.md` e em NOTICE. Versão: CBO 2002, nome próprio da tabela. dataVersion: 2023-06-22, a data impressa como "Data: 22/06/2023" na primeira página de `mte-cbo-lista`, porque o CSV não traz data (DEC-132).

O que as fontes não resolvem: o ato que aprova a CBO 2002, não lido; se a licença vale além da leitura do projeto (DEC-121); e os livros 2 e 3 do MTE, que estas regras não usam.

## Licença (análise para DEC-121)

Esta é a leitura do texto, não parecer jurídico. A decisão de entregar a tabela é de Pietro (2026-12-22, DEC-121).

1. **O que o rodapé diz.** "Todo o conteúdo deste site está publicado sob a licença Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada." O CSV está em uma página desse site (`cbo2002-ocupacao.csv`, na lista de downloads). Pela letra, o rodapé cobre o CSV. A página não cita o arquivo, e o CSV não traz aviso de licença próprio (o cabeçalho é `CODIGO;TITULO`).
2. **Copiar e distribuir com crédito, sem mudar nada.** Pela nossa leitura, permitido. A seção 3 dá o direito de reproduzir e distribuir a obra. A seção 4 exige: incluir o código da licença ou a URI "with every copy of the Work You Distribute"; manter os avisos ("keep intact all notices that refer to this License"); e a seção 4(b) exige o nome do autor original ou da parte indicada para atribuição ("Attribution Parties"), "if supplied", e o título, "if supplied". A URI é exigida "to the extent reasonably practicable", e só "if any" que o licenciante especifique, salvo se ela não se refere ao aviso de direitos autorais ou à informação de licença. O crédito pode ser dado "in any reasonable manner". A seção 4(b) também proíbe sugerir apoio ou vínculo com o MTE.
3. **Mudar só o formato (CSV para outro formato, mesmo conteúdo).** A seção 3, último parágrafo, diz: "The above rights include the right to make such modifications as are technically necessary to exercise the rights in other media and formats." Uma conversão de formato sem mudar uma linha do conteúdo parece caber nessa frase. Não é certo: a seção 1 define Adaptação como um trabalho baseado na obra, que inclui "any other form in which the Work may be recast, transformed, or adapted including in any form recognizably derived from the original". Mudar a ordem, as colunas ou o esquema, ou acrescentar campos, provavelmente é adaptação, e não vemos esse direito na seção 3.
4. **Tabela completa dentro de um pacote de software.** A seção 1 não trata como adaptação uma "Collection", em que "the Work is included in its entirety in unmodified form along with one or more other contributions". Um pacote com código e dados pode caber, mas o texto não diz; é a leitura mais fraca.
5. **Base alternativa que não foi lida.** A Lei 9.610/1998, art. 8, IV, exclui de proteção "os textos de ... leis, decretos, regulamentos, decisões judiciais e demais atos oficiais". O art. 8, V, exclui as "informações de uso comum tais como calendários, agendas, cadastros ou legendas". Se a tabela é ato oficial (IV) ou informação de uso comum (V) depende do ato que a aprova, que não foi lido. Não se decide aqui sem esse texto e sem a opinião de Pietro.

Conclusão, pela nossa leitura: a cópia integral, sem mudança, com crédito e aviso, é permitida pela licença. A conversão de formato sem mudança de conteúdo é provavelmente permitida pela seção 3. Qualquer outra mudança fica fora da licença, pela leitura das seções 1 e 3. `cbo.get` e `cbo.isValid` entregam a tabela inteira, sem mudança, com crédito (DEC-121).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cbo.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cbo.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cbo.get` | lookup | `(value: string) -> record or none` | nenhuma | nenhum (C-NULL-1) |
| `cbo.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

Um registro é `{code, title}`: o código de seis dígitos e o título como impresso.

## Normalização

- Aplicam-se C-NORM-1, C-NORM-2, C-NORM-3, C-NORM-4 e C-NORM-7.
- Separadores (C-NORM-3): o hífen só na forma impressa `NNNN-NN` (DEC-122). Espaço é separador em qualquer posição (DEC-11). Ponto, ou qualquer outro símbolo, é inválido.
- Forma canônica: seis dígitos ASCII, por exemplo `010105`.
- Máscara de exibição (`format`): `NNNN-NN`, como o MTE a imprime, por exemplo `0101-05`.

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cbo.R1` | Um código CBO 2002 tem seis dígitos. Todas as 2.694 linhas da tabela têm seis dígitos, e nenhuma se repete | parse, format | `mte-cbo-ocupacao`, coluna CODIGO; `mte-cbo-lista` | official | read |
| `cbo.R2` | `parse` aceita os seis dígitos ou a forma impressa `NNNN-NN`, e devolve os seis dígitos. Hífen fora da posição 5 da forma impressa, ponto ou outro símbolo é inválido (DEC-122). Espaços são separadores em qualquer posição (C-NORM-3) | parse | `mte-cbo-lista`, coluna `CBO 2002` | official | read |
| `cbo.R3` | Um código é válido quando é um dos 2.694 códigos da tabela (pertinência). `get` devolve o registro desse código; sem ele, devolve `none` | get, isValid | `mte-cbo-ocupacao`, coluna CODIGO | official | read |
| `cbo.R4` | `format` devolve `NNNN-NN` para seis dígitos. Não confere a tabela (C-SIG-2) | format | `mte-cbo-lista`, coluna `CBO 2002` (exemplo `6125-10`) | official | read |
| `cbo.R5` | `get` e `isValid` leem o valor como `parse` (R1 e R2). Um valor que `parse` recusa dá `none` em `get` e `false` em `isValid`, sem erro (C-NULL-1, C-SIG-1) | get, isValid | C-NULL-1, C-SIG-1 | convention | n/a |
| `cbo.R6` | Quando mais de uma regra falha, vale a primeira nesta ordem: teto e tipo do valor (C-NORM-8, R1); símbolo, isto é, qualquer caractere que não é letra ASCII, dígito ASCII nem separador (R2); letra ASCII ou tamanho errado (R1) | parse, format, get, isValid | C-NORM-8, C-SIG-12 | convention | n/a |

## Casos de borda

- `""` e `"   "`: `parse` lança `invalid_input` (R1).
- `"  010105 "`: válido depois de retirar os espaços (C-NORM-3). `parse` devolve `010105`.
- `"0101-05"`: `parse` devolve `010105` (R2).
- `"01010"` (cinco dígitos) e `"0101050"` (sete): `parse` e `format` lançam `invalid_input` (R1).
- `"010 105"`: `parse` devolve `010105` (C-NORM-3).
- Letras ou dígitos de largura total: `parse` lança `invalid_input`.
- `"010106"`: não é linha da tabela (R3). `isValid` dá `false`, e `get` dá `none`.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `010105` | parse | `010105` | R1, R2 | official | `mte-cbo-ocupacao`, primeira linha (Oficial general da aeronáutica) |
| `010105` | format | `0101-05` | R4 | official | `mte-cbo-lista`, forma impressa |
| `0101-05` | parse | `010105` | R2 | official | `mte-cbo-lista`, forma impressa |
| `01010` | parse | `invalid_input` | R1 | derived | cinco dígitos |
| `010 105` | parse | `010105` | R2, C-NORM-3 | derived | espaço é separador |
| `251205` | get | `{code: 251205, title: Economista}` | R3 | official | `mte-cbo-ocupacao`, linha 251205 |
| `010106` | isValid | `false` | R3 | derived | não é linha da tabela |

Distribuição: todo pacote que inclua `spec/data/cbo.json` leva junto `spec/data/cbo.NOTICE.md` e a linha de crédito de NOTICE (CC BY-ND 3.0, seção 4(a) e 4(b)). Condição de conclusão da tarefa que gera os pacotes CBO: entregar o arquivo de crédito junto com a tabela e verificar que ele existe. Hoje nenhum pacote inclui a tabela.

## Pontos em aberto

1. **Licença.** Decidida por Pietro em 2026-12-22: a tabela entra inteira, sem mudança, com crédito (DEC-121). A leitura da licença é nossa, não é lei decidida. O enquadramento pela Lei 9.610, art. 8, IV ou V, depende do ato que aprova a CBO 2002, não lido.
2. **Data.** O CSV não traz data. O dataVersion é 2023-06-22, a data impressa no relatório da lista (`mte-cbo-lista`, primeira página). A página do MTE deixa vazias as datas de atualização (DEC-132).
3. **Não lidos.** Os livros 2 e 3 em PDF do MTE e o ato que aprova a CBO 2002.
