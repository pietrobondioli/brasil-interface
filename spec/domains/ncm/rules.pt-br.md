# Itens NCM (`ncm`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `ncm.format` (official, read), `ncm.isValid` (official, read), `ncm.parse` (official, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A NCM (Nomenclatura Comum do Mercosul) classifica mercadorias para o comércio. Seu item de oito dígitos aparece impresso `NNNN.NN.NN`, por exemplo `0101.21.00`. O arquivo do Siscomex arquivado em 2026-12-20 tem 10.516 itens, todos vigentes nessa data. O arquivo também traz linhas de capítulo, posição e subposição, que não são itens. Para `0101.21` a linha do arquivo não existe: o cabeçalho é `0101.2` (`- Cavalos:`).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `siscomex-ncm` | Siscomex, arquivo da NCM (download JSON), Resolução Gecex 948/2026 | 1 | `Nomenclaturas[].Codigo`, dez caracteres (NNNN.NN.NN) | read | Lido em 2026-12-20. Cabeçalho "Vigente em 20/12/2026". Todo registro tem Data_Fim 31/12/9999 |

Dados: licença não declarada no arquivo (DEC-133). Versão: Resolução Gecex 948/2026, como o arquivo a nomeia. dataVersion: 2026-12-20, a data em que o arquivo diz estar vigente (DEC-132).

O que as fontes não resolvem: as extensões tarifárias `Ex`, que o arquivo não traz (DEC-125); o texto da Resolução Gecex 948/2026, que não foi lido aqui.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `ncm.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `ncm.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `ncm.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

## Normalização

- Aplicam-se C-NORM-1, C-NORM-2, C-NORM-3, C-NORM-4, C-NORM-7 e C-NORM-8.
- Separadores (C-NORM-3): o espaço ASCII em qualquer posição (DEC-11). Um ponto vale só no lugar impresso, `NNNN.NN.NN`, e só se o código estiver completo; em outro lugar ele é inválido como `ncm.R3` (DEC-244, que substitui a regra do ponto da DEC-125).
- Forma canônica (C-NORM-6): oito dígitos ASCII, por exemplo `01012100`.
- Máscara de exibição (`format`): `NNNN.NN.NN`, como o arquivo do Siscomex a imprime.
- Quando um valor falha a forma (R1) e a pertinência (R2), a regra informada é R1 (DEC-242).
- A tabela guarda só os códigos dos itens, sem descrição. As demais linhas do arquivo ficam de fora (DEC-240).

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `ncm.R1` | Um item NCM tem oito dígitos. O arquivo do Siscomex o imprime como NNNN.NN.NN, dez caracteres com dois pontos | format, parse, isValid | `siscomex-ncm`, `Codigo` | official | read |
| `ncm.R2` | Um código é válido quando é um dos 10.516 itens do arquivo. Capítulos, posições e subposições não são itens. O arquivo tem o cabeçalho `0101.2`, e não tem a linha `0101.21` (DEC-240) | isValid | `siscomex-ncm`, `Codigo` | official | read |
| `ncm.R3` | Um ponto vale só no lugar impresso, NNNN.NN.NN, e só se o código estiver completo; em outro lugar ele torna o valor inválido (`format` e `parse` levantam `invalid_input`; `isValid` é `false`). Espaços são separadores em qualquer posição. `format` devolve a máscara de R1; `parse` devolve os oito dígitos (DEC-244, DEC-125) | format, parse, isValid | DEC-244, C-NORM-3 | convention | n/a |

## Casos de borda

- `"0101.21.00"`: válido. `format` e `parse` devolvem `0101.21.00` e `01012100`.
- `"01012100"`: válido. Ponto não é necessário.
- `"0101 21 00"`: válido. O espaço é separador (C-NORM-3).
- `"0101.21"` (seis dígitos; o arquivo não tem essa linha, só `0101.2`): `isValid` é `false`. `parse` lança `invalid_input` (R1).
- `"0101.21.001"` e `"0101.21.0"`: `isValid` é `false`. Não são itens.
- `"0101.21.00 Ex 01"`: `isValid` é `false`. As extensões `Ex` não estão no arquivo (DEC-125).
- `""`: `format` e `parse` lançam `invalid_input`.
- Letras ou dígitos de largura total: inválidos.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `0101.21.00` | isValid | true | R1, R2 | official | `siscomex-ncm`, registro `0101.21.00` (descrição: "-- Reprodutores de raça pura") |
| `0101.2` | isValid | false | R2 | derived | cabeçalho do arquivo (`- Cavalos:`), não é item |
| `0101.21` | isValid | false | R2 | derived | não é linha do arquivo, nem item |
| `01012100` | format | `0101.21.00` | R1, R3 | derived | forma canônica para máscara |
| `0101 21 00` | parse | `01012100` | R3 | derived | espaço é separador |
| `01.01.21.00` | parse | `invalid_input` | R3 | derived | ponto fora do lugar impresso (DEC-244) |

## Pontos em aberto

1. **Extensões Ex.** O arquivo não tem nenhuma. Fora do escopo até a lista Ex da Nomenclatura ser lida (DEC-125).
2. **Ato.** A Resolução Gecex 948/2026 é citada pelo arquivo, mas não foi lida.
3. **Retrato.** As regras descrevem o arquivo como estava em 2026-12-20. Mudanças posteriores não foram conferidas.
4. **Licença.** O arquivo não declara nenhuma (DEC-133).
