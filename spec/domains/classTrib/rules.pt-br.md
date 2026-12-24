# Códigos cClassTrib (`classTrib`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `classTrib.get` (consensus, read), `classTrib.isValid` (consensus, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O cClassTrib (Código de Classificação Tributária) é um código de seis dígitos que dá o tratamento tributário de IBS e CBS de um item no layout do documento fiscal eletrônico. O portal da SVRS lista 173 códigos. Os três primeiros dígitos de cada código são um código CST (ver `cstIbsCbs`). Todo código arquivado mantém essa estrutura.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `svrs-cclasstrib` | Portal da SVRS, Classificação Tributária (listas de CST e de cClassTrib) | 2 | a lista de cClassTrib (173 códigos) e a lista de CST (18) | read | Cópia da página do portal, 2026-12-20. A página não traz versão nem licença |
| `svrs-informe-tecnico` | Informe Técnico 2025.002 v1.71 (outubro de 2026), cópia de terceiro | 1 | o histórico de versões (seção 07) | read | Lido em 2026-12-22 em reformatributaria.com, não no SVRS. O texto não traz a lista de códigos; as tabelas estão em planilha e no portal. Dá o portal SVRS como local oficial |
| `lc-214-2025` | LC 214/2025 | 1 | o texto sobre o regime de IBS e CBS | read | Nomeia o regime, não os códigos |

Dados: licença não declarada na página (DEC-133). Versão: a cópia tem todos os códigos que a v1.70 criou (000006, 200055, 200056, 400003, 400004, 550026 a 550029), então é a v1.70 ou posterior. A v1.71 muda indicadores (indDIR em 410003 e 410999), que a cópia não traz; por isso v1.70 e v1.71 não se distinguem. dataVersion: 2026-12-20, a data da cópia (DEC-132).

O que a fonte não resolve: a versão exata (v1.70 ou v1.71) e a lista de códigos da planilha do Informe, que não foi arquivada. Sem a planilha ou uma cópia oficial, o rótulo é `consensus`, não `official` (DEC-128).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `classTrib.get` | lookup | `(value: string) -> record or none` | nenhuma | nenhum (C-NULL-1) |
| `classTrib.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

Um registro é `{code, description, cst, validFrom, validUntil}`: o código de seis dígitos, a descrição como impressa, o código CST (os três primeiros dígitos) e a vigência (`validFrom`, `validUntil`; `validUntil` é nulo enquanto o registro está em vigor).

## Normalização

- Aplicam-se C-NORM-1, C-NORM-2, C-NORM-3, C-NORM-4, C-NORM-7 e C-NORM-8.
- Separadores (C-NORM-3): o espaço ASCII em qualquer posição (DEC-11). A fonte imprime o código sem separador. Hífen e ponto são caracteres inválidos.
- Forma canônica: seis dígitos ASCII, por exemplo `000001`.
- Máscara de exibição: nenhuma. Não há `format`.
- Quando um valor falha a forma (R1) e a pertinência (R2), a regra informada é R1 (DEC-242). A tabela é gerada e conferida por `spec/tools/classtrib_data.py` (DEC-241).
- Vigência (DEC-245): 220001, 220002 e 220003 terminaram em 2026-01-01. Continuam válidos, porque um registro conta se esteve em vigor alguma vez (C-SIG-11), e `get` devolve o `validUntil` deles. Um argumento de data (`asOf`) pode vir depois sem quebrar isto.

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `classTrib.R1` | Um código cClassTrib tem seis dígitos. Os três primeiros são um código CST da tabela `cstIbsCbs`, então todo código começa por um dos 18 códigos CST (DEC-129) | get, isValid | `svrs-cclasstrib`, lista de cClassTrib e lista de CST | consensus | read |
| `classTrib.R2` | Um valor é válido quando, depois de R1, é um dos 173 códigos da lista do portal SVRS (DEC-128) | isValid | `svrs-cclasstrib`, lista de cClassTrib | consensus | read |
| `classTrib.R3` | `get` devolve `code` (seis dígitos), `description` (como impressa no portal), `cst` (os três primeiros dígitos) e a vigência: `validFrom` (a data de início da página) e `validUntil` (a data de fim, nula enquanto o registro está em vigor). Um registro que terminou continua válido (C-SIG-11, DEC-245). Devolve `none` quando R1 ou R2 não valem (C-NULL-1) | get | `svrs-cclasstrib`, lista de cClassTrib | convention | n/a |

## Casos de borda

- `""`: `isValid` é `false`. `get` não devolve nada (C-NULL-1).
- `"000001"`: válido. Descrição `Situações tributadas integralmente pelo IBS e CBS.`. CST `000`.
- `"000007"`: não está na página. `isValid` é `false`.
- `"000-001"` e `"00001"`: inválidos (R1).
- `" 410999 "`: válido depois de retirar os espaços (C-NORM-3).
- `"41 0999"`: válido, como `"410999"` (C-NORM-3).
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

1. **Planilha e cópia oficial.** O Informe lido é v1.71, de terceiro. A planilha com as tabelas não foi arquivada. Para rotular como `official`, arquivar a planilha ou a cópia do portal e conferir a versão (DEC-128).
2. **Retrato.** A página é um retrato de 2026-12-20. Mudanças depois dessa data não foram conferidas.
3. **Estrutura.** R1 usa o prefixo do código. Não é uma consulta separada ao CST, que a visão agrupada da página daria (DEC-129).
4. **Licença.** A página não declara nenhuma (DEC-133).
