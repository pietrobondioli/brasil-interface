# Subclasses CNAE (`cnae`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `cnae.format` (pendente), `cnae.get` (official, read, ainda sem contrato), `cnae.isValid` (official, read, ainda sem contrato), `cnae.parse` (official, read, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A CNAE (Classificação Nacional de Atividades Econômicas) classifica a atividade econômica de uma empresa. Seu nível mais fino é a subclasse, um código de sete dígitos como `4929902`, impresso `NN.NN-N-NN` nos documentos do IBGE. A API do IBGE dá 1.332 subclasses no arquivo, e todo id tem sete dígitos.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `ibge-cnae-api` | IBGE, subclasses da CNAE (API v2, `cnae/subclasses`) | 1 | campos `id` e `descricao` de cada registro | read | Lida em 2026-12-20. A resposta não traz versão nem licença |

Dados: licença não declarada na resposta (DEC-133). Versão: não declarada pela resposta. A nota do catálogo diz CNAE 2.3, que o arquivo não confirma. dataVersion: a data da coleta, 2026-12-20 (DEC-132).

O que as fontes não resolvem: a versão da CNAE (o manual do IBGE não foi lido); a máscara de exibição da subclasse (nenhuma fonte arquivada a imprime, DEC-123).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cnae.format` | format | `(value: string) -> string` | nenhuma | **pendente** (DEC-123): sem fonte de máscara |
| `cnae.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cnae.get` | lookup | `(value: string) -> record or none` | nenhuma | nenhum (C-NULL-1) |
| `cnae.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

Um registro é `{code, description}`: o código de sete dígitos e o texto `descricao` como servido.

## Normalização

- Aplicam-se C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-7.
- Separadores (C-NORM-3): nenhum dentro do código (DEC-123). Espaços no início e no fim são retirados. Forma com máscara é inválida.
- Forma canônica: sete dígitos ASCII, por exemplo `4929902`.
- Máscara de exibição: nenhuma ainda. `format` fica pendente até uma fonte dar uma.

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cnae.R1` | Um código de subclasse tem sete dígitos. Todos os 1.332 registros têm id de sete dígitos, e nenhum id se repete | parse, get, isValid | `ibge-cnae-api`, campo `id` | official | read |
| `cnae.R2` | Um código é válido quando é um dos 1.332 ids de subclasse que a API devolve em 2026-12-20 (DEC-124) | get, isValid | `ibge-cnae-api`, campo `id` | official | read |
| `cnae.R3` | `parse` mantém os sete dígitos. Forma com máscara é recusada (DEC-123) | parse | DEC-123 | convention | n/a |
| `cnae.R4` | `get` devolve o id e o texto `descricao` como servido, sem mudar caixa ou acentos | get | `ibge-cnae-api`, campo `descricao` | convention | n/a |

## Casos de borda

- `""`: `parse` lança `invalid_input`. `isValid` é `false`.
- `"4929902"`: válido. `get` devolve o registro com a descrição (R2).
- `" 4929902 "`: válido depois de retirar os espaços.
- `"49.29-9-02"`: `parse` lança `invalid_input` (R3). `isValid` é `false`.
- `"492990"` (seis dígitos): `parse` lança `invalid_input` (R1).
- `"0000000"`: `isValid` é `false` e `get` não devolve nada. Não é linha.
- Dígitos de largura total: inválidos (C-NORM-4).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `4929902` | get | registro com `descricao` `TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO, INTERMUNICIPAL, INTERESTADUAL E INTERNACIONAL` | R2, R4 | official | `ibge-cnae-api`, id `4929902` |
| `1610204` | get | `descricao` `SERRARIAS SEM DESDOBRAMENTO DE MADEIRA EM BRUTO - RESSERRAGEM` | R2, R4 | official | `ibge-cnae-api`, id `1610204` |
| `4929903` | isValid | true | R2 | official | `ibge-cnae-api`, id `4929903` |
| `49.29-9-02` | parse | `invalid_input` | R3 | derived | forma com máscara recusada (DEC-123) |
| `0000000` | isValid | false | R2 | derived | não é linha |

## Pontos em aberto

1. **Versão.** A resposta não declara nenhuma. Confirmar a versão no manual do IBGE antes de escrever "CNAE 2.3" em qualquer lugar (DEC-124 e Lacunas de fonte).
2. **Máscara.** `format` precisa de uma fonte que imprima `NN.NN-N-NN` (DEC-123).
3. **Rótulo.** As regras são rotuladas `official` por julgamento de que o serviço do IBGE é o texto do órgão emissor (DEC-124). Pietro pode preferir `consensus`.
4. **Licença.** A resposta não declara nenhuma (DEC-133).
