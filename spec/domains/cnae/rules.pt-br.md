# Subclasses CNAE (`cnae`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `cnae.format` (official, read), `cnae.get` (official, read), `cnae.isValid` (official, read), `cnae.parse` (official, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A CNAE (Classificação Nacional de Atividades Econômicas) classifica a atividade econômica de uma empresa. Seu nível mais fino é a subclasse, um código de sete dígitos como `4929902`, impresso `NNNN-N/NN` (`4929-9/02`) no livro do IBGE e da CONCLA para a CNAE-Subclasses 2.3. A API do IBGE dá 1.332 subclasses, e todo id tem sete dígitos.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `ibge-cnae-v23-livro` | IBGE/CONCLA, CNAE-Subclasses para Uso da Administração Pública, Versão 2.3 | 1 | seção 1.6 (estrutura e códigos); seção 2.2 (códigos e denominações) | read | Lido em 2026-12-22 (608 páginas). Diz que a Resolução CONCLA 02/2018 foi publicada no DOU em 20/11/2018 e entrou em vigor em 01/01/2019. Imprime a subclasse como `0111-3/01` |
| `ibge-cnae-api` | IBGE, subclasses da CNAE (API v2, `cnae/subclasses`) | 1 | campos `id` e `descricao` de cada registro | read | Lida em 2026-12-20. A resposta não traz versão nem licença |

Dados: o livro não declara licença (imprime `© IBGE. 2020`), e a API também não (DEC-133). A tabela é tratada como a de municípios, com atribuição ao IBGE no aviso `NOTICE` (DEC-214). Versão: CNAE-Subclasses 2.3, com 21 seções, 87 divisões, 285 grupos, 673 classes e 1.332 subclasses, como o livro as declara (os totais de grupos e classes não batem com os códigos, ver Conferência). dataVersion: 2018-11-20, a data de publicação da Resolução CONCLA 02/2018 que aprovou a versão (DEC-132).

Conferência (DEC-212): os 1.332 códigos estão impressos no livro, e o livro imprime 8 códigos da versão 2.2 a mais, fora da lista (source-gaps/cnae.md). O livro confere 21 seções, 87 divisões e 1.332 subclasses. Ele diz 285 grupos e 673 classes, mas os códigos que imprime dão 283 e 671. A diferença é exatamente 2 grupos e 2 classes sem subclasse: os grupos 47.9 e 70.1 e as classes 47.90-3 e 70.10-7, impressos no livro sem subclasse abaixo deles. Os totais do livro podem vir da CNAE 2.0 (não verificado). Isso não se resolve com as fontes (ponto em aberto 3).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cnae.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cnae.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cnae.get` | lookup | `(value: string) -> record or none` | nenhuma | nenhum (C-NULL-1) |
| `cnae.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

Um registro é `{code, description}`: o código de sete dígitos e o texto `descricao` como servido.

## Normalização

- Aplicam-se C-NORM-1, C-NORM-2, C-NORM-3, C-NORM-4 e C-NORM-7.
- Separadores (C-NORM-3): o espaço ASCII em qualquer posição (DEC-11). O traço e a barra só na forma impressa `NNNN-N/NN` (DEC-123).
- Forma canônica: sete dígitos ASCII, por exemplo `4929902`.
- Máscara de exibição (`format`): `NNNN-N/NN`, como o livro a imprime, por exemplo `4929-9/02`.

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cnae.R1` | Um código de subclasse tem sete dígitos. Todos os 1.332 registros têm id de sete dígitos, e nenhum id se repete | parse, get, isValid | `ibge-cnae-api`, campo `id`; `ibge-cnae-v23-livro`, seção 1.6 | official | read |
| `cnae.R2` | Um código é válido quando é um dos 1.332 ids de subclasse que a API devolve em 2026-12-20 (DEC-124) | get, isValid | `ibge-cnae-api`, campo `id` | official | read |
| `cnae.R3` | `parse` devolve os sete dígitos. Tira os espaços em qualquer posição (C-NORM-3) e aceita os sete dígitos ou a forma impressa `NNNN-N/NN`, devolvendo os sete dígitos dela. Outra máscara, como `NN.NN-N-NN`, é recusada (DEC-123, DEC-155) | parse | `ibge-cnae-v23-livro`, seção 2.2 (forma impressa) | official | read |
| `cnae.R4` | `get` devolve o id e o texto `descricao` como servido, sem mudar caixa, acentos ou espaços | get | `ibge-cnae-api`, campo `descricao` | convention | n/a |
| `cnae.R5` | `format` devolve `NNNN-N/NN` para sete dígitos. Não confere a tabela (C-SIG-2) | format | `ibge-cnae-v23-livro`, seção 1.6 e 2.2 (exemplo `0111-3/01`) | official | read |
| `cnae.R6` | Um valor errado quebra a primeira regra desta ordem que falha. Mais de 256 caracteres (C-NORM-8), ou um valor que não é texto: R1. Senão: (1) símbolo ASCII que não seja `-` nem `/`: R3; (2) letra, letra acentuada, dígito fora do ASCII ou outro caractere: R1; (3) `-` ou `/` fora da forma impressa `NNNN-N/NN`: R3; (4) outro número de dígitos: R1 (DEC-211) | format, parse | DEC-211 | convention | n/a |

## Casos de borda

- `""`: `parse` lança `invalid_input`. `isValid` é `false`.
- `"4929902"`: válido. `get` devolve o registro com a descrição (R2).
- `" 4929902 "`: válido depois de retirar os espaços.
- `"49 29902"`: válido, `parse` devolve `4929902` (R3).
- `"4929-9/02"`: `parse` devolve `4929902` (R3). `isValid` é `true`.
- `"49.29-9-02"`: `parse` lança `invalid_input` (R3). `isValid` é `false`. O livro não imprime essa forma.
- `"492990"` (seis dígitos): `parse` lança `invalid_input`; `format` também (R5).
- `"0000000"`: `isValid` é `false` e `get` não devolve nada. Não é linha.
- Dígitos de largura total: inválidos (C-NORM-4).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `4929902` | get | registro com `descricao` `TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO, INTERMUNICIPAL, INTERESTADUAL E INTERNACIONAL` | R2, R4 | official | `ibge-cnae-api`, id `4929902` |
| `1610204` | get | `descricao` `SERRARIAS SEM DESDOBRAMENTO DE MADEIRA EM BRUTO - RESSERRAGEM` | R2, R4 | official | `ibge-cnae-api`, id `1610204` |
| `4929903` | isValid | true | R2 | official | `ibge-cnae-api`, id `4929903` |
| `4929902` | format | `4929-9/02` | R5 | official | `ibge-cnae-v23-livro`, forma impressa |
| `4929-9/02` | parse | `4929902` | R3 | official | `ibge-cnae-v23-livro`, forma impressa |
| `49.29-9-02` | parse | `invalid_input` | R3 | derived | outra máscara, recusada (DEC-123) |
| `0000000` | isValid | false | R2 | derived | não é linha |

## Pontos em aberto

1. **Rótulo.** As regras são rotuladas `official` porque o livro do IBGE/CONCLA e a API do IBGE são publicações do órgão responsável. A API é o dado; o livro confirma versão e máscara (DEC-124). Pietro pode preferir `consensus` para a lista.
2. **Licença.** Nem o livro nem a API declaram licença (DEC-133). Decisão do coordenador (bob), DEC-214: a tabela segue o tratamento da tabela de municípios, com atribuição no `NOTICE`. Não é uma licença publicada pelo IBGE para a CNAE.
3. **Grupos e classes.** O livro diz 285 grupos e 673 classes; os 1.332 códigos que ele imprime (e os da API) dão 283 e 671. A diferença é exatamente os grupos 47.9 e 70.1 e as classes 47.90-3 e 70.10-7, sem subclasse. Os totais do livro podem vir da CNAE 2.0 (não verificado). Nenhuma linha da tabela muda, porque ela está no nível da subclasse. Ver source-gaps/cnae.md.
