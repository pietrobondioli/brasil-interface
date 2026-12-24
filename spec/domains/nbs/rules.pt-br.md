# Serviços NBS (`nbs`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `nbs.format` (official, read), `nbs.get` (official, read), `nbs.isValid` (official, read), `nbs.parse` (official, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A NBS (Nomenclatura Brasileira de Serviços, Intangíveis e Outras Operações que Produzam Variações no Patrimônio) classifica serviços. Os códigos da versão 2.0 têm nove dígitos, impressos `N.NNNN.NN.NN`. As duas cópias do Anexo I da Portaria Conjunta RFB/SCS 2.000/2018 trazem 920 códigos, cada um com um título. Esta doc aceita 915: os 7 em disputa ficam de fora (ponto em aberto 1). Os códigos finais são os códigos; as linhas de cabeçalho acima deles não são.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `nbs-anexo-i-2.0` | Cópia do MDIC do Anexo I, NBS 2.0 | 1 | p. 5: como se forma um código (itens a a f); as linhas de código | read | Lida em 2026-12-22 (68 páginas; texto por pdftotext). Os rodapés das páginas citam a Portaria Conjunta RFB/SCS 1.429/2018 |
| `rfb-scs-2000-2018` | Portaria Conjunta RFB/SCS 2.000, 18/12/2018 | 1 | arts. 1 e 2 | read | Lida na página de normas da Receita (impressão em `rfb-scs-2000-2018`). Art. 1: os Anexos I e II substituem os da Portaria 1.429/2018, que aprovou a 2.0. O texto do DOU não foi lido |
| `rfb-scs-2000-2018-anexo-i` | Anexo I da 2.000/2018, cópia da Receita | 1 | os códigos | read | Lida em 2026-12-22 (920 códigos; texto por pdftotext). Difere de `nbs-anexo-i-2.0` em 4 códigos e 3 títulos (ponto em aberto 1) |
| `portaria-me-413-2019` | Portaria ME 413/2019 (DOU 21/08/2019) | 1 | arts. 10 e 11 | read | Art. 10: até o procedimento dos arts. 5º e 8º, aplica-se a versão 2.0 dos Anexos I e II da 2.000/2018. Art. 11 II: revoga a Portaria Conjunta RFB/SCS 1.429/2018 |
| `mdic-nbs` | Página da NBS no MDIC | 1 | a página de links da NBS | read | Diz que "As versões atuais da NBS e das NEBS podem ser obtidas na página eletrônica abaixo" (linhas 826-828). O link é a Portaria Conjunta RFB / SCS nº 2000, de 18 de dezembro de 2018. O texto arquivado não contém "2.0" nem painel de códigos |
| `lc-214-2025` | LC 214/2025 | 1 | o texto que cita o ato da NBS | read | Cita "Portaria Conjunta RFB/SECEX nº 2.000, de 18 de dezembro de 2018". Seus anexos imprimem 84 códigos NBS, todos presentes no Anexo I |

Tabela: `data.nbs`, em `spec/data/nbs.json` (915 linhas; DEC-231). Construída e conferida por `spec/tools/nbs_data.py`; as 7 linhas fora estão em `spec/data/nbs.changes.md`.

Dados: o rodapé do MDIC diz que todo o conteúdo do site está sob CC BY-ND 3.0 (`mdic-nbs`, linha 1440). O anexo é ato oficial: a Lei 9.610/1998, art. 8, IV, exclui de proteção de direitos autorais os textos de leis, decretos e demais atos oficiais (`lei-9610-1998`; DEC-133). Versão: NBS 2.0 (DEC-126). dataVersion: 2018-12-20, a data de publicação no DOU que o texto arquivado declara (DEC-132).

O que as fontes não resolvem: qual dos dois textos do Anexo I vale para os 7 códigos em disputa (ponto em aberto 1); o texto do DOU da Portaria 2.000/2018, que não foi alcançado; a NEBS (Anexo II), que está fora do escopo (DEC-126).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `nbs.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `nbs.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `nbs.get` | lookup | `(value: string) -> record or none` | nenhuma | nenhum (C-NULL-1) |
| `nbs.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

Um registro é `{code, title}`: o código canônico de nove dígitos e o título como impresso.

## Normalização

- Aplicam-se C-NORM-1, C-NORM-2, C-NORM-3, C-NORM-4, C-NORM-7 e C-NORM-8.
- Separadores (C-NORM-3): o ponto, em qualquer posição, e o espaço ASCII (DEC-11, DEC-127).
- Forma canônica (C-NORM-6): nove dígitos ASCII, o primeiro deles `1`, por exemplo `101011100`.
- Máscara de exibição (`format`): `N.NNNN.NN.NN`, como o Anexo I a imprime.

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `nbs.R1` | Um código NBS 2.0 tem nove dígitos. O primeiro é `1`, o dígito de serviço. Depois vêm o capítulo (2 dígitos), a posição (2), a subposição de primeiro nível (1), a subposição de segundo nível (1), o item (1) e o subitem (1). Impresso `N.NNNN.NN.NN` | todas | `nbs-anexo-i-2.0`, p. 5 (itens a a f) | official | read |
| `nbs.R2` | Um código é válido quando é um dos 915 códigos finais que as duas cópias do Anexo I dão com o mesmo código e o mesmo título. Os 7 códigos em disputa (ponto em aberto 1) são inválidos. Linhas de cabeçalho, como `1.0101.2`, não são códigos (DEC-126, DEC-127) | isValid, get | `nbs-anexo-i-2.0`, `rfb-scs-2000-2018-anexo-i`, linhas de código | official | read |
| `nbs.R3` | `get` devolve o código de nove dígitos e o título impresso na sua linha. Título que passa de uma linha, ou de uma página, é unido; hífen impresso no fim da linha fica (DEC-232) | get | `nbs-anexo-i-2.0`, linhas de código | convention | n/a |
| `nbs.R4` | `format` devolve a máscara de R1. `parse` devolve os nove dígitos. Valor que não tem nove dígitos depois da normalização, ou cujo primeiro dígito não é `1`, é entrada inválida pela R1 (C-SIG-2) | format, parse | R1, C-SIG-2 | convention | n/a |

## Casos de borda

- `"1.0101.11.00"`: válido. `get` devolve `Serviços de construção de edificações residenciais de um e dois pavimentos`.
- `"101011100"`: válido. Não precisa de pontos.
- `"1.0101.2"`: `isValid` é `false`. Linha de cabeçalho, não é código (R2).
- `"2.0101.11.00"`: `parse` lança `invalid_input` (o primeiro dígito deve ser 1, R1). `isValid` é `false`.
- `"1.0101.11"` (oito dígitos): `parse` lança `invalid_input` (R1).
- `"1.0101.99.00"`: `isValid` é `false`. Não é linha do Anexo I.
- `"1.0402.11.10"`: `isValid` é `false` (R2). Código em disputa: a Receita o imprime, o MDIC não (ponto em aberto 1). `format` ainda devolve `1.0402.11.10`, porque é a forma sintática (R1).
- Letras ou dígitos de largura total: inválidos.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `1.0101.11.00` | get | título `Serviços de construção de edificações residenciais de um e dois pavimentos` | R2, R3 | official | `nbs-anexo-i-2.0`, linha de código |
| `101011100` | format | `1.0101.11.00` | R1, R4 | derived | forma canônica para máscara |
| `1.0101.2` | isValid | false | R2 | derived | linha de cabeçalho |
| `2.0101.11.00` | parse | `invalid_input` | R1 | derived | primeiro dígito não é 1 |
| `1.0101.99.00` | isValid | false | R2 | derived | não é linha do Anexo I |
| `1.0402.11.10` | isValid | false | R2 | derived | código em disputa entre as duas cópias (ponto em aberto 1) |

## Pontos em aberto

1. **Qual Anexo I vale.** Há duas cópias: a da Receita, que a página do ato oferece (`rfb-scs-2000-2018-anexo-i`), e a do MDIC (`nbs-anexo-i-2.0`). Cada uma tem 920 códigos. Os códigos diferem em dois pares: `1.0402.11.10` e `1.0402.11.90` só na Receita; `1.0402.11.11` e `1.0402.11.19` só no MDIC. Três códigos comuns têm título diferente: `1.0501.24.22` (ferroviário na Receita, rodoviário no MDIC), `1.0505.10.00` (operador ou motorista) e `1.1404.49.00` ("de análise e de exames" ou "análise e exames"). Os 7 ficam fora da tabela (R2). O texto do DOU da Portaria 2.000/2018 não está arquivado. A escolha de uma cópia depende de decisão de Pietro ou da leitura do DOU.
2. **Nome.** A LC 214 escreve "RFB/SECEX". O texto do ato escreve "RFB / SCS"; o ato está resolvido.
3. **Escopo.** A NEBS (Anexo II) está fora do escopo.
4. **Notas de capítulo.** As notas em torno de 1.2407 e 1.2508 não foram comparadas entre as cópias. Nenhuma função usa cabeçalhos de capítulo nem notas (R2).
5. **Notas.** As notas de seção e de capítulo condicionam a classificação, não a validade. As funções não classificam, então não são usadas aqui.
