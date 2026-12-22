# Códigos cClassTrib (`classTrib`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `classTrib.get` (consensus, read, ainda sem contrato), `classTrib.isValid` (consensus, read, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O cClassTrib (Código de Classificação Tributária) é um código de seis dígitos que dá o tratamento tributário de IBS e CBS de um item no layout do documento fiscal eletrônico. O portal da SVRS lista 173 códigos. Os três primeiros dígitos de cada código são um código CST (ver `cstIbsCbs`). Todo código arquivado mantém essa estrutura.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `svrs-cclasstrib` | Portal da SVRS, Classificação Tributária (listas de CST e de cClassTrib) | 2 | a lista de cClassTrib (173 códigos) e a lista de CST (18) | read | Cópia da página do portal, 2026-12-20. A página não traz versão nem licença |
| `svrs-informe-tecnico` | Informe Técnico das tabelas de CST e cClassTrib | 1 | não lido | cited | Não coletado nesta mudança. Traz as tabelas normativas. Sua versão é necessária (DEC-128) |
| `lc-214-2025` | LC 214/2025 | 1 | o texto sobre o regime de IBS e CBS | read | Nomeia o regime, não os códigos |

Dados: licença não declarada na página (DEC-133). Versão: não declarada na página. A nota do catálogo cita o Informe Técnico v1.70/1.71, que o arquivo não confirma. dataVersion: 2026-12-20, a data da cópia (DEC-132).

O que a fonte não resolve: o texto e a versão do Informe Técnico. Até ele ser lido, o rótulo é `consensus`, não `official` (DEC-128).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `classTrib.get` | lookup | `(value: string) -> record or none` | nenhuma | nenhum (C-NULL-1) |
| `classTrib.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

Um registro é `{code, description, cst}`: o código de seis dígitos, a descrição como impressa e o código CST (os três primeiros dígitos).

## Normalização

- Aplicam-se C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-7.
- Separadores (C-NORM-3): nenhum. Espaços no início e no fim são retirados. Hífen ou espaço interno é inválido.
- Forma canônica: seis dígitos ASCII, por exemplo `000001`.
- Máscara de exibição: nenhuma. Não há `format`.

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `classTrib.R1` | Um código cClassTrib tem seis dígitos. Os três primeiros são um código CST, então todo código começa por um dos 18 códigos CST (DEC-129) | get, isValid | `svrs-cclasstrib`, lista de cClassTrib e lista de CST | consensus | read |
| `classTrib.R2` | Um código é válido quando é um dos 173 códigos da página da SVRS (DEC-128) | isValid | `svrs-cclasstrib`, lista de cClassTrib | consensus | read |
| `classTrib.R3` | `get` devolve o código, a descrição e o CST, como impressos na página | get | `svrs-cclasstrib`, lista de cClassTrib | convention | n/a |

## Casos de borda

- `""`: `isValid` é `false`. `get` não devolve nada (C-NULL-1).
- `"000001"`: válido. Descrição `Situações tributadas integralmente pelo IBS e CBS.`. CST `000`.
- `"000007"`: não está na página. `isValid` é `false`.
- `"000-001"` e `"00001"`: inválidos (R1).
- `" 410999 "`: válido depois de retirar os espaços (C-NORM-3).
- `"550029"`: válido, descrição `Zona de Processamento de Exportação`. `550014` tem a mesma descrição; descrições iguais não tornam dois códigos um só.
- `"000006"`: válido. A página imprime a descrição como `Situações tributadas integralmente pelo IBS e CBS.realizadas por autônomo` (sem espaço após o ponto). O texto é mantido como impresso.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `000001` | isValid | true | R1, R2 | consensus | `svrs-cclasstrib`, lista de cClassTrib |
| `550029` | get | descrição `Zona de Processamento de Exportação`, CST `550` | R1, R3 | consensus | `svrs-cclasstrib`, lista de cClassTrib |
| `000007` | isValid | false | R2 | derived | não está na página |
| `000-001` | isValid | false | R1 | derived | hífen recusado |

## Pontos em aberto

1. **Informe Técnico.** Seu texto e sua versão são necessários para rotular as regras como `official` (DEC-128).
2. **Retrato.** A página é um retrato de 2026-12-20. Mudanças depois dessa data não foram conferidas.
3. **Estrutura.** R1 usa o prefixo do código. Não é uma consulta separada ao CST, que a visão agrupada da página daria (DEC-129).
4. **Licença.** A página não declara nenhuma (DEC-133).
