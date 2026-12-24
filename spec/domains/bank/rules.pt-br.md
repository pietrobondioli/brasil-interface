# Participantes do STR (`bank`)

> Catálogo (gerado, não editar): família `payments` · `bank.getByCode` (official, read), `bank.getByIspb` (official, read), `bank.list` (official, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

Os participantes do STR (Sistema de Transferência de Reservas) são as instituições do sistema de pagamentos brasileiro. Cada um tem um ISPB, identificador de 8 dígitos. Quem participa da compensação também tem um código de 3 dígitos (`Número_Código`, o antigo código COMPE). A lista oficial é o arquivo `ParticipantesSTR.csv`, publicado pelo BCB, com 474 linhas de dados.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `bcb-participantes-str` | `ParticipantesSTR.csv`, lista de participantes do STR (BCB) | 1 | Colunas `ISPB`, `Nome_Reduzido`, `Número_Código`, `Participa_da_Compe`, `Acesso_Principal`, `Nome_Extenso`, `Início_da_Operação` | read | Lido no arquivo arquivado: UTF-8 com BOM, 474 linhas de dados, ISPB sem repetição. Licença ODbL (DEC-66): a entrega leva o aviso. O arquivo não traz data de publicação nem versão |

O que a fonte **não** resolve: a data ou a versão do arquivo, e se um código de compensação tem outra regra além de ter 3 dígitos. A coluna `Número_Código` tem `n/a` em 7 linhas e `0` em 3 linhas (DEC-110).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `bank.getByCode` | lookup | `(code: string) -> Bank \| none` | nenhuma | nenhum (retorna `none`) |
| `bank.getByIspb` | lookup | `(ispb: string) -> Bank \| none` | nenhuma | nenhum (retorna `none`) |
| `bank.list` | list | `() -> list<Bank>` | nenhuma | nenhum (lista vazia não ocorre) |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-7. C-NORM-5 não se aplica (só dígitos).
- Separadores (C-NORM-3): o espaço ASCII, em qualquer posição: as pontas por C-NORM-2, o meio por C-NORM-3 (DEC-155). Nenhum outro separador.
- Alfabeto: ISPB, 8 dígitos ASCII. Código, 3 dígitos ASCII.
- Sem preenchimento (C-NORM-7): `1` não é `001`, e `0000000` (7 dígitos) não é um ISPB.
- Forma canônica: ISPB `00000000`; código `001`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `bank.R1` | Todo ISPB do arquivo tem 8 dígitos ASCII. Só um valor de 8 dígitos pode dar uma linha | getByIspb | `bcb-participantes-str` (coluna `ISPB`: 474 valores de 8 dígitos) | official | read |
| `bank.R2` | Um valor sem linha dá `none`, por qualquer motivo (vazio, tamanho errado depois que saem os espaços, letras, outro símbolo, não string). Os espaços saem antes (C-NORM-3, DEC-155). Nunca dá erro | getByCode, getByIspb | C-NULL-1 | convention | n/a |
| `bank.R3` | `getByIspb` devolve a linha cujo ISPB é igual à chave. O ISPB não se repete no arquivo | getByIspb | `bcb-participantes-str` (coluna `ISPB`, sem repetição) | official | read |
| `bank.R4` | Um código de compensação tem 3 dígitos. Têm código 464 linhas. As 7 linhas com `n/a` e as 3 linhas com `0` (Balcão B3, Câmara B3 e Câmbio B3) não têm código (DEC-110) | getByCode | `bcb-participantes-str` (coluna `Número_Código`); DEC-110 | official | read |
| `bank.R5` | `getByCode` devolve a linha cujo código de 3 dígitos é igual à chave. Os 464 códigos são únicos | getByCode | `bcb-participantes-str` (coluna `Número_Código`) | official | read |
| `bank.R6` | `list` devolve as 474 linhas do arquivo | list | `bcb-participantes-str` (474 linhas de dados) | official | read |
| `bank.R7` | `list` ordena pela chave ISPB, em ordem crescente de texto (C-NULL-2) | list | C-NULL-2 | convention | n/a |
| `bank.R8` | O registro devolvido tem: ISPB; nome reduzido; código (ou `none`, R4); se participa da compensação (`true` para `Sim`, `false` para `Não`); acesso principal (`RSFN` ou `Internet`); nome por extenso; e início da operação em data ISO `AAAA-MM-DD`, convertida de `dd/mm/aaaa` | getByCode, getByIspb, list | `bcb-participantes-str` (cabeçalho); conversão de data: convenção | convention | n/a |

## Casos de borda

- `" 001 "`: válido após o aparo (C-NORM-2). Devolve o Banco do Brasil.
- `"1"` e `"01"`: sem linha (C-NORM-7). `none`.
- `"000"`: nenhuma linha tem esse código. `none` (R5).
- `"0"`: é o código das linhas Balcão B3, Câmara B3 e Câmbio B3. A recomendação de DEC-110 é que essas linhas não tenham código, então `getByCode("0")` dá `none`.
- `"n/a"`: não é código. `none`.
- `"0000000"` (7 dígitos) e `"000000000"` (9 dígitos) como ISPB: `none` (R1, R2).
- `"28719664"` (ISPB de Balcão B3): devolve a linha, com código `none` (R4, DEC-110).
- `"00038166"` (ISPB do Bacen, código `n/a`): devolve a linha, com código `none`.
- Chave com letras ou dígitos de largura cheia (por exemplo `"１２３"`): `none` (C-NORM-4, R2).
- Chave com mais de 256 caracteres: `none` sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `001` | getByCode | ISPB `00000000`, `BCO DO BRASIL S.A.` | R5, R8 | official | `bcb-participantes-str` (linha 1) |
| `341` | getByCode | ISPB `60701190`, `ITAÚ UNIBANCO S.A.` | R5, R8 | official | `bcb-participantes-str` |
| `104` | getByCode | ISPB `00360305`, `CAIXA ECONOMICA FEDERAL` | R5, R8 | official | `bcb-participantes-str` |
| `00000000` | getByIspb | `BCO DO BRASIL S.A.`, código `001` | R3, R8 | official | `bcb-participantes-str` |
| `00038166` | getByIspb | `Bacen`, código `none` | R3, R4 | official | `bcb-participantes-str` (código `n/a`) |
| `28719664` | getByIspb | `Balcão B3`, código `none` | R3, R4 | official | `bcb-participantes-str` (código `0`, DEC-110) |
| `1` | getByCode | `none` | R2 | derived | C-NORM-7 |
| `000` | getByCode | `none` | R5 | derived | nenhuma linha tem esse código |
| `0000000` | getByIspb | `none` | R1, R2 | derived | 7 dígitos |
| (sem entrada) | list | 474 linhas, a primeira é `00000000` | R6, R7 | official | `bcb-participantes-str` |

## Pontos em aberto

1. **Código `0`** (DEC-110). Três linhas têm `0` na coluna do código. Um código COMPE tem 3 dígitos, e `0` não é um. A recomendação é que essas linhas não tenham código. A alternativa é guardar `0` como código.
2. **Data do arquivo** (C-VER-3). O CSV não traz data de publicação nem versão. A data de busca (20/12/2026) é nossa, não da fonte. Até o BCB dizer a data, a versão do dado fica como a data de busca (DEC-111).
3. **Licença ODbL** (DEC-66). O arquivo é ODbL. A entrega precisa do aviso. O texto da licença não está arquivado; a referência é a própria licença ODbL.
4. **Frequência de mudança.** A lista de participantes muda ao longo do tempo. O arquivo arquivado é de 2026-12-20. Não há método de atualização nesta versão.
