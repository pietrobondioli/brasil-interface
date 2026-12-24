# Itens da lista de serviços (`serviceItem`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `serviceItem.get` (official, read), `serviceItem.isValid` (official, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O item da lista de serviços é o código de um serviço na lista anexa à LC 116/2003, sobre a qual incide o ISS municipal. A lista tem 40 itens e 205 subitens distintos (213 linhas; 8 subitens aparecem duas vezes, DEC-130). Cinco deles são vetados, sem redação: ficam de fora, e 200 códigos são válidos (DEC-230). Cada subitem é escrito `N.NN`, por exemplo `1.01` (Análise e desenvolvimento de sistemas).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `lc-116-2003` | Lei Complementar 116/2003, lista anexa (texto consolidado do Planalto) | 1 | a lista: subitens `N.NN`, itens 1 a 40 | read | Lida em 2026-12-20. Oito subitens aparecem duas vezes, com a redação de 2003 e a redação da LC 157/2016 (1.03, 1.04, 7.16, 11.02, 13.05, 14.05, 16.01, 25.02). Os 205 códigos distintos somam 213 linhas. Vale a redação posterior (DEC-130). O texto diz que não substitui o publicado no DOU |
| `lc-214-2025` | LC 214/2025 | 1 | art. 508 (altera a LC 116); todo o texto pesquisado por referências à lista | read | Nenhuma referência a item ou subitem da lista (DEC-131) |

Dados: ato legal; nenhuma licença é afirmada para ele (DEC-133). Versão: LC 116/2003 com a redação da LC 157/2016, como o Planalto a consolida. dataVersion: 2003-08-01, a data de publicação no DOU que o texto arquivado declara ("publicado no DOU de 1º.8.2003", DEC-132).

O que as fontes não resolvem: o texto no DOU (a página do Planalto não é o DOU); qualquer lei posterior que mude a lista depois do retrato de 2026-12-20.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `serviceItem.get` | lookup | `(value: string) -> record or none` | nenhuma | nenhum (C-NULL-1) |
| `serviceItem.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

Um registro é `{code, description}`: o código do subitem e a redação vigente.

## Normalização

- Aplicam-se C-NORM-1, C-NORM-2, C-NORM-3 e C-NORM-8.
- Separadores (C-NORM-3): o espaço ASCII em qualquer posição (DEC-11). O ponto faz parte do código.
- Forma canônica: a forma impressa `N.NN`. O item não tem zero à esquerda (1 a 40), depois um ponto, depois um subitem de dois dígitos (DEC-130).
- Máscara de exibição: nenhuma. Não há `format`.

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `serviceItem.R1` | Um código de subitem é `N.NN`: o item de 1 a 40 sem zero à esquerda, um ponto e um subitem de dois dígitos | get, isValid | `lc-116-2003`, lista anexa | official | read |
| `serviceItem.R2` | Um código é válido quando é um dos 200 subitens com redação impressos na lista anexa. Os 5 vetados não são códigos (DEC-230, DEC-131) | isValid | `lc-116-2003`, lista anexa; `lc-214-2025` | official | read |
| `serviceItem.R3` | `get` devolve o subitem com a redação vigente: a redação da LC 157/2016 onde o texto imprime as duas (DEC-130, DEC-232) | get | `lc-116-2003`, lista anexa (itens 1.03, 1.04 e outros) | official | read |

## Casos de borda

- `"1.01"`: válido.
- `"01.01"`: `isValid` é `false` (zero à esquerda, DEC-130). `get` não devolve nada.
- `"1.1"`: `isValid` é `false`.
- `"41.01"`: `isValid` é `false`. Não existe o item 41.
- `"3.01"`: `isValid` é `false`. Subitem vetado, sem redação (DEC-230).
- `"40.01"`: válido, `Obras de arte sob encomenda.`
- `"1.03"`: válido. `get` devolve a redação da LC 157/2016: `Processamento, armazenamento ou hospedagem de dados, textos, imagens, vídeos, páginas eletrônicas, aplicativos e sistemas de informação, entre outros formatos, e congêneres.`
- `" 1.02 "`: válido depois de retirar os espaços.
- `"1. 02"`: válido, como `"1.02"` (C-NORM-3).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `1.01` | get | `Análise e desenvolvimento de sistemas.` | R1, R3 | official | `lc-116-2003`, lista anexa |
| `1.03` | get | a redação da LC 157/2016 (ver o caso acima) | R3 | official | `lc-116-2003`, lista anexa |
| `01.01` | isValid | false | R1 | derived | zero à esquerda |
| `41.01` | isValid | false | R2 | derived | não existe o item 41 |

## Pontos em aberto

1. **Texto do DOU.** A consolidação do Planalto não foi comparada com o texto no DOU da LC 116/2003 (ver Lacunas de fonte).
2. **Leis posteriores.** Uma lei posterior pode mudar a lista. A data do retrato é 2026-12-20.
3. **Notas.** As regras leem os códigos e a redação. As notas que situam alguns serviços (por exemplo o local de incidência do ISS) não são lidas.
