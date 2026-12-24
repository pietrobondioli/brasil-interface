# Códigos CST IBS/CBS (`cstIbsCbs`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `cstIbsCbs.get` (consensus, read), `cstIbsCbs.isValid` (consensus, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CST IBS/CBS (Código de Situação Tributária) é um código de três dígitos para a situação tributária de uma operação sob IBS e CBS. O portal da SVRS lista 18 códigos. Todo código cClassTrib (ver `classTrib`) começa por um deles.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `svrs-cclasstrib` | Portal da SVRS, Classificação Tributária (lista de CST) | 2 | a lista de CST (18 códigos) | read | Cópia da página do portal, 2026-12-20. A página não traz versão nem licença |
| `svrs-informe-tecnico` | Informe Técnico 2025.002 v1.71 (outubro de 2026), cópia de terceiro | 1 | o texto, seções 02 e 03 | read | Lido em 2026-12-22 (ver `classTrib`). O texto não traz a lista de códigos CST |
| `lc-214-2025` | LC 214/2025 | 1 | o texto sobre o regime de IBS e CBS | read | Nomeia o regime, não os códigos |

Dados: licença não declarada na página (DEC-133). Versão: não declarada na página (ver `classTrib`). dataVersion: 2026-12-20, a data da cópia (DEC-132).

O que a fonte não resolve: a lista de códigos CST na planilha do Informe, que não foi arquivada (ver `classTrib`). Até ela ser lida, o rótulo é `consensus` (DEC-128).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cstIbsCbs.get` | lookup | `(value: string) -> record or none` | nenhuma | nenhum (C-NULL-1) |
| `cstIbsCbs.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

Um registro é `{code, description, validFrom, validUntil}`: o código de três dígitos, a descrição como impressa e a vigência (`validFrom`, `validUntil`; `validUntil` é nulo enquanto o registro está em vigor).

## Normalização

- Aplicam-se C-NORM-1, C-NORM-2, C-NORM-3, C-NORM-4, C-NORM-7 e C-NORM-8.
- Separadores (C-NORM-3): o espaço ASCII em qualquer posição (DEC-11). A fonte não imprime separador.
- Forma canônica: três dígitos ASCII, por exemplo `000`.
- Máscara de exibição: nenhuma. Não há `format`.
- Quando um valor falha a forma (R1) e a pertinência (R2), a regra informada é R1 (DEC-242). A tabela é gerada e conferida por `spec/tools/classtrib_data.py` (DEC-241).
- Vigência (DEC-245): a página dá a cada CST uma data de início (`validFrom`) e nenhuma data de fim, então `get` devolve `validUntil` nulo nos 18.

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cstIbsCbs.R1` | Um código CST IBS/CBS tem três dígitos | get, isValid | `svrs-cclasstrib`, lista de CST | consensus | read |
| `cstIbsCbs.R2` | Um valor é válido quando, depois de R1, é um dos 18 códigos da lista do portal SVRS: 000, 010, 011, 200, 220, 221, 222, 400, 410, 510, 515, 550, 620, 800, 810, 811, 820, 830 (DEC-128) | isValid | `svrs-cclasstrib`, lista de CST | consensus | read |
| `cstIbsCbs.R3` | `get` devolve `code` e `description`, como impressa no portal: por exemplo `410` com `Imunidade e não incidência`, e a vigência: `validFrom` (a data de início da página) e `validUntil` (a data de fim, nula enquanto em vigor; nenhum dos 18 tem) (DEC-245). Devolve `none` quando R1 ou R2 não valem (C-NULL-1) | get | `svrs-cclasstrib`, lista de CST | convention | n/a |

## Casos de borda

- `""`: `isValid` é `false`. `get` não devolve nada (C-NULL-1).
- `"000"`: válido. Descrição `Tributação integral`.
- `"001"` e `"0000"`: `isValid` é `false`.
- `"00"`: `isValid` é `false`. `get` não devolve nada.
- `" 410 "`: válido depois de retirar os espaços.
- `"4 10"`: válido, como `"410"` (C-NORM-3).
- `"41O"` (letra O no lugar do zero): `isValid` é `false`.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `830` | isValid | true | R1, R2 | consensus | `svrs-cclasstrib`, lista de CST |
| `550` | get | descrição `Suspensão` | R1, R3 | consensus | `svrs-cclasstrib`, lista de CST |
| `001` | isValid | false | R2 | derived | não está na página |

## Pontos em aberto

1. **Planilha.** A lista de CST está na planilha do Informe, não arquivada. Sem ela, o rótulo não pode ser `official` (DEC-128).
2. **Retrato.** A lista é um retrato de 2026-12-20. Mudanças posteriores não foram conferidas.
3. **Completude.** A lista da página pode diferir do Informe. Só o Informe resolve a completude.
4. **Regime.** A LC 214/2025 nomeia o regime, não os códigos.
