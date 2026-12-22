# Serviços NBS (`nbs`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `nbs.format` (official, read, ainda sem contrato), `nbs.get` (official, read, ainda sem contrato), `nbs.isValid` (official, read, ainda sem contrato), `nbs.parse` (official, read, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A NBS (Nomenclatura Brasileira de Serviços, Intangíveis e Outras Operações que Produzam Variações no Patrimônio) classifica serviços. Os códigos da versão 2.0 têm nove dígitos, impressos `N.NNNN.NN.NN`. O Anexo I da Portaria Conjunta RFB/SCS 2.000/2018 traz 920 códigos, cada um com um título. Os códigos finais são os códigos; as linhas de cabeçalho acima deles não são.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `nbs-anexo-i-2.0` | Cópia do MDIC do Anexo I, NBS 2.0 | 1 | p. 5: como se forma um código (itens a a f); as linhas de código | read | Lida em 2026-12-22 (68 páginas; texto por pdftotext). Os rodapés das páginas citam a Portaria Conjunta RFB/SCS 1.429/2018 |
| `rfb-scs-2000-2018` | Portaria Conjunta RFB/SCS 2.000, 18/12/2018 | 1 | arts. 1 e 2 | read | Lida na página de normas da Receita (impressão em `rfb-scs-2000-2018`). Art. 1: os Anexos I e II substituem os da Portaria 1.429/2018, que aprovou a 2.0. O texto do DOU não foi lido |
| `rfb-scs-2000-2018-anexo-i` | Anexo I da 2.000/2018, cópia da Receita | 1 | os códigos | read | Lida em 2026-12-22 (920 códigos; texto por pdftotext). Difere de `nbs-anexo-i-2.0` em 2 códigos e 4 títulos (ponto em aberto 1) |
| `mdic-nbs` | Página da NBS no MDIC | 1 | o texto "Versão 2.0"; o rodapé | read | Diz que a 2.0 é a versão atual. O painel de códigos é um relatório Power BI, não lido |
| `lc-214-2025` | LC 214/2025 | 1 | o texto que cita o ato da NBS | read | Cita "Portaria Conjunta RFB/SECEX nº 2.000, de 18 de dezembro de 2018". Seus anexos imprimem 84 códigos NBS, todos presentes no Anexo I |

Dados: o rodapé do MDIC indica CC BY-ND 3.0 para o site. O anexo é ato legal, e nenhuma licença é afirmada para ele (DEC-133). Versão: NBS 2.0 (DEC-126). dataVersion: 2018-12-18, a data do ato (DEC-132). A data de publicação não foi lida.

O que as fontes não resolvem: qual das duas cópias do Anexo I vale (ponto em aberto 1); o texto do DOU da Portaria 2.000/2018; a NEBS (Anexo II), que está fora do escopo (DEC-126).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `nbs.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `nbs.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `nbs.get` | lookup | `(value: string) -> record or none` | nenhuma | nenhum (C-NULL-1) |
| `nbs.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

Um registro é `{code, title}`: o código canônico de nove dígitos e o título como impresso.

## Normalização

- Aplicam-se C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-7.
- Separadores (C-NORM-3): o ponto, em qualquer posição, e o espaço ASCII (DEC-11, DEC-127).
- Forma canônica (C-NORM-6): nove dígitos ASCII, o primeiro deles `1`, por exemplo `101011100`.
- Máscara de exibição (`format`): `N.NNNN.NN.NN`, como o Anexo I a imprime.

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `nbs.R1` | Um código NBS 2.0 tem nove dígitos. O primeiro é `1`, o dígito de serviço. Depois vêm o capítulo (2 dígitos), a posição (2), a subposição de primeiro nível (1), a subposição de segundo nível (1), o item (1) e o subitem (1). Impresso `N.NNNN.NN.NN` | todas | `nbs-anexo-i-2.0`, p. 5 (itens a a f) | official | read |
| `nbs.R2` | Um código é válido quando é um dos 920 códigos finais do Anexo I. Linhas de cabeçalho, como `1.0101.2`, não são códigos (DEC-127) | isValid, get | `nbs-anexo-i-2.0`, linhas de código | official | read |
| `nbs.R3` | `get` devolve o código e o título impresso na sua linha. Título que passa de uma linha é unido | get | `nbs-anexo-i-2.0`, linhas de código | convention | n/a |
| `nbs.R4` | `format` devolve a máscara de R1. `parse` devolve os nove dígitos. Valor que não tem nove dígitos depois da normalização, ou cujo primeiro dígito não é `1`, é entrada inválida | format, parse | R1, C-SIG-2 | convention | n/a |

## Casos de borda

- `"1.0101.11.00"`: válido. `get` devolve `Serviços de construção de edificações residenciais de um e dois pavimentos`.
- `"101011100"`: válido. Não precisa de pontos.
- `"1.0101.2"`: `isValid` é `false`. Linha de cabeçalho, não é código (R2).
- `"2.0101.11.00"`: `parse` lança `invalid_input` (o primeiro dígito deve ser 1, R4). `isValid` é `false`.
- `"1.0101.11"` (oito dígitos): `parse` lança `invalid_input` (R4).
- `"1.0101.99.00"`: `isValid` é `false`. Não é linha do Anexo I.
- Letras ou dígitos de largura total: inválidos.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `1.0101.11.00` | get | título `Serviços de construção de edificações residenciais de um e dois pavimentos` | R2, R3 | official | `nbs-anexo-i-2.0`, linha de código |
| `101011100` | format | `1.0101.11.00` | R1, R4 | derived | forma canônica para máscara |
| `1.0101.2` | isValid | false | R2 | derived | linha de cabeçalho |
| `2.0101.11.00` | parse | `invalid_input` | R4 | derived | primeiro dígito não é 1 |
| `1.0101.99.00` | isValid | false | R2 | derived | não é linha do Anexo I |

## Pontos em aberto

1. **Qual Anexo I vale.** Há duas cópias oficiais. A da Receita é a que a página do ato oferece (`rfb-scs-2000-2018-anexo-i`). A do MDIC é `nbs-anexo-i-2.0`. Os dois têm 920 códigos, mas diferem em 2 códigos: `1.0402.11.10` e `1.0402.11.90` na Receita, `1.0402.11.11` e `1.0402.11.19` no MDIC. Diferem também em 4 títulos: `1.0402.11.x` (todos), `1.0501.24.22` (ferroviário ou rodoviário), `1.0505.10.00` (operador ou motorista), `1.1404.49.00` ("de análise e de exames" ou "análise e exames"). Os rodapés dos dois citam 1.429, e o ato diz que a 2.000 substitui os anexos da 1.429. A data de publicação de cada cópia não foi lida. Os exemplos desta doc não usam os códigos em conflito. A escolha depende de decisão de Pietro ou da cópia do DOU.
2. **Nome.** A LC 214 escreve "RFB/SECEX". O texto do ato escreve "RFB / SCS".
3. **Escopo.** A NEBS (Anexo II) e o painel Power BI estão fora do escopo.
4. **Notas.** As notas de seção e de capítulo condicionam a classificação, não a validade. As funções não classificam, então não são usadas aqui.
