# Datas e feriados (`date`)

> Catálogo (gerado, não editar): família `calendar` · `date.addBusinessDays` (consensus, cited), `date.convertToWords` (convention, ainda sem contrato), `date.differenceInBusinessDays` (consensus, cited), `date.getHolidays` (consensus, cited), `date.isBusinessDay` (consensus, cited), `date.isHoliday` (consensus, cited), `date.subBusinessDays` (consensus, cited)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

Diz se um dia do calendário é feriado no Brasil. Há dois escopos. O nacional vale no país inteiro. O estadual vale numa UF, e só para as UFs com linhas na tabela. Feriado municipal fica fora (DEC-58). A função trata um dia do calendário: não lê hora nem fuso. Os feriados são uma tabela de dados, uma linha por regra (R14). `getHolidays` lista os feriados de um ano.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `lei-662-1949` | Lei 662/1949, com a redação da Lei 10.607/2002 | 1 | art. 1; art. 4 | read | Texto do Planalto em `spec/evidence`. Feriados fixos 1/1, 21/4, 1/5, 7/9, 2/11, 15/11, 25/12 (art. 1, redação da Lei 10.607/2002). Vigência na publicação (art. 4) |
| `lei-6802-1980` | Lei 6.802/1980 | 1 | art. 1 | read | 12/10 (Nossa Senhora Aparecida). Texto em `spec/evidence` |
| `lei-14759-2023` | Lei 14.759/2023 | 1 | art. 1; art. 2 | read | 20/11 (Consciência Negra) como feriado nacional (art. 1). Vigora na publicação (art. 2), DOU de 22/12/2023. O primeiro 20/11 nacional é em 2024 |
| `lei-9093-1995` | Lei 9.093/1995, art. 1 (I a III) e art. 2 | 1 | art. 1 I-III; art. 2 | read | Art. 1: feriados civis. Art. 2: até quatro feriados religiosos municipais, incluída a Sexta-feira da Paixão. Não é base de feriado nacional (ponto em aberto 1) |
| `mgi-portaria-11460-2025` | Portaria MGI 11.460/2025 | 1 | art. 1; art. 2; art. 5 IV | read | Calendário federal de 2026 (DOU 30/12/2025, Seção 1, p. 59; `spec/evidence`). Lista os 9 feriados nacionais fixos e Paixão de Cristo (03/04) como `(feriado nacional)`, mais pontos facultativos (incl. 16/02, 05/06 e Dia do Servidor em 28/10, art. 1 XIII). Ato administrativo federal (não é lei); art. 2 observa a data magna estadual e art. 5 IV veda outros feriados estaduais. |
| `dr-partc` | Compilação secundária de pesquisa (dez. 2026), Parte C | 2 | C1, C2, C3 | read | Cita as leis estaduais, as decisões do STF e a tabela de 2026. Tier 2: é indício, não prova de lei |
| `stf-adi-7898`, `stf-adi-4820`, `stf-adi-3940` | ADI 7898 (RJ), ADI 4820 (AP), ADI 3940 (RO) | 1 | acórdãos / página de andamento | read | Textos lidos em 21/12/2026 (`spec/evidence`). **ADI 7898** (acórdão completo): julga improcedente a ação contra a Lei 11.002/2025 (RJ, Corpus Christi; ementa grafa 2015 por erro); art. 1 diz "primeira quinta-feira após decorridos sessenta dias do Domingo de Páscoa" e art. 2 vigência na publicação (data não consta). Não menciona Carnaval (Lei 5.243/2008). **ADI 4820** (20/09/2018, unânime): declara inconstitucional a Lei 1.696/2012 (AP, 25/07 Dia de São Tiago); não menciona a Lei 2.430/2019. **ADI 3940** (20/03/2020, página de andamento): declara inconstitucional a Lei 1.026/2001 (RO), mas não diz o que a lei instituía nem cita 18/06 ou Dia do Evangélico. |

Leis estaduais não têm id em `sources.json` (ponto em aberto 6). A coluna `source` da tabela de feriados traz o nome da lei, e `dr-partc` quando a compilação a lista.

Nenhum texto de lei estadual está em `spec/evidence` (DEC-75). Por isso a situação de uma linha estadual é `cited` ou `unconfirmed`, nunca `read`. Leituras de portais e PDFs estaduais feitas antes não são prova no repositório até os textos entrarem em `spec/evidence` (ponto em aberto 6).

O que as fontes **não** resolvem:
- a data de vigência da Lei 11.002/2025 (RJ), ponto em aberto 8;
- se a Sexta-feira Santa é feriado nacional por lei (R4), ponto em aberto 1;
- o texto das leis estaduais (nenhum está em `spec/evidence`);
- o ano de publicação das leis estaduais de 20/11 (AM, AP, RJ, SP), ponto em aberto 7.

Citações erradas, não readicionar:
- Lei 9.093/1995 art. 2 como base de feriado nacional. Esse artigo trata de feriados religiosos municipais.
- Lei 12.519/2011 para 20/11. É "Dia Nacional", não feriado.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `date.isHoliday` | predicate | `(date: date, options?) -> bool` | `uf?: uf`. Sem ela, escopo nacional (R8) | `invalid_argument` (UF ou opção desconhecida), `unsupported` (UF em espera, R7). Data ruim dá `false` (R2) |
| `date.getHolidays` | list | `(year: int, options?) -> list<Holiday>` | `uf?: uf`. Sem ela, escopo nacional (R8) | `invalid_argument` (ano fora de 1 a 9999, R16; UF ou opção desconhecida), `unsupported` (UF em espera, R7) |
| `date.isBusinessDay` | predicate | `(date: date, options?) -> bool` | `uf?: uf` | como `isHoliday`; data ruim dá `false` (C-SIG-1, DEC-260) |
| `date.addBusinessDays` | calendar | `(date: date, n: int, options?) -> date` | `uf?: uf` | `invalid_input` (data ruim); `invalid_argument` (`n` negativo, R18); `out_of_range` (R18); para `uf`, como `isHoliday` |
| `date.subBusinessDays` | calendar | `(date: date, n: int, options?) -> date` | `uf?: uf` | como `addBusinessDays` (R19) |
| `date.differenceInBusinessDays` | calendar | `(startDate: date, endDate: date, options?) -> int` | `uf?: uf` | `invalid_input` (data ruim); para `uf`, como `isHoliday` (R20) |
| `date.convertToWords` | convert | `(value: string) -> string` | - | `invalid_input` (R21). Construída sobre `number.convertToWords` (R22); DEC-146, DEC-154 |

`date` é uma string ISO `AAAA-MM-DD` em toda linguagem (C-SIG-10, DEC-71). `uf` é opção, não argumento de posição (C-SIG-9, DEC-72). Os tipos de retorno seguem a tabela de tipos de C-SIG (seção 1).

Registro `Holiday` (R15), o item de `getHolidays`:

| Campo | Tipo | Significado |
|---|---|---|
| `date` | `date` | Dia do feriado, `AAAA-MM-DD` |
| `name` | `string` | Nome do feriado, em português (coluna `name` da tabela) |
| `scope` | `string` | `BR` para feriado nacional, ou o código da UF (`SP`) |

Com `uf`, `getHolidays` devolve os nacionais (`scope` `BR`) e os da UF (`scope` a UF). Para UF em espera, levanta `unsupported` em qualquer ano (R7). Sem `uf`, só os nacionais.

`isHoliday` e `getHolidays` não têm `asOf` (C-SIG-11, DEC-74). `isHoliday` recebe a data, e `getHolidays` recebe o ano. Cada feriado é checado na própria data contra `validFrom` e `validUntil` (R14). Um `asOf` só mudaria o resultado se alguém quisesse a lista "como estava" numa data de consulta diferente da data do feriado. Nenhum caso de uso aqui pede isso. Se pedir, vira opção nova, com DEC.

## Normalização

- **Data:** um dia do calendário gregoriano como `AAAA-MM-DD`, sem hora e sem fuso (R1, C-SIG-10). Forma com hora (`2026-12-25T00:00`) não é data: valor ruim (R2).
- **UF:** duas letras ASCII, sem diferença de maiúscula, com trim (C-NORM-2, C-NORM-9). UF desconhecida: `invalid_argument`.
- **Ano (`getHolidays`):** inteiro de 1 a 9999 (R16). Fora disso: `invalid_argument`.
- Sem separadores, sem alfabeto e sem máscara de exibição. Data não é identificador.

## Regras

| Rule id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `date.R1` | A função avalia um dia do calendário. Hora e fuso não entram. Quem chama reduz o instante ao dia local antes | todas as funções com data | DEC-150 | convention | - |
| `date.R2` | Uma string que não é data real (`2026-02-30`, `2026-2-3`, `2026-12-25T00:00`) é valor ruim: `isHoliday` e `isBusinessDay` devolvem `false`; as demais funções com data levantam `invalid_input` | isHoliday, isBusinessDay; demais funções com data | C-SIG-1; C-SIG-10 | convention | - |
| `date.R3` | Feriados nacionais fixos: 1/1, 21/4, 1/5, 7/9, 12/10, 2/11, 15/11, 20/11 e 25/12. Escopo nacional (sem `uf`), e também com `uf` (R6). O 20/11 vale a partir de 2023-12-22 (R14) | isHoliday, getHolidays (e isBusinessDay, addBusinessDays, subBusinessDays, differenceInBusinessDays) | `lei-662-1949` art. 1 (1/1, 21/4, 1/5, 7/9, 2/11, 15/11, 25/12; redação da Lei 10.607/2002); `lei-6802-1980` art. 1 (12/10); `lei-14759-2023` art. 1 (20/11) e art. 2 (vigência) | official | read |
| `date.R4` | Sexta-feira Santa é feriado nacional: Páscoa menos 2 dias. Base: prática federal (calendário de 2026 da Portaria MGI 11.460/2025 art. 1 V e contagem de dias úteis no CPC), segundo `dr-partc` C1 e C2. A portaria é ato administrativo, não lei: `lei-9093-1995` art. 2 a trata como feriado religioso municipal. Pendente de decisão (ponto em aberto 1) | isHoliday, getHolidays (e isBusinessDay, addBusinessDays, subBusinessDays, differenceInBusinessDays) | `mgi-portaria-11460-2025` art. 1 V (`read`); `dr-partc` C1 e C2 (03/04/2026); `lei-9093-1995` art. 2 (em sentido contrário) | consensus | cited |
| `date.R5` | Não são feriados no escopo nacional: Carnaval (16/02 e 17/02 em 2026), Quarta-feira de Cinzas (18/02, até as 14h), Véspera de Tiradentes (20/04), Corpus Christi (04/06), pós-Corpus Christi (05/06 em 2026), Dia do Servidor Público federal (28/10 em 2026), 24/12 e 31/12 (após as 13h) e demais pontos facultativos federais. `isHoliday` sem `uf` devolve `false` para eles | isHoliday, getHolidays | `mgi-portaria-11460-2025` art. 1 II-IV, VI, IX-X, XIII, XVII, XIX (`read`); `dr-partc` C1 e C2 | consensus | cited |
| `date.R6` | Com `uf`, a resposta é `true` se a data for feriado nacional (R3, R4) ou cair numa linha de feriado da UF em vigor naquela data. Caso contrário, `false`. O escopo da UF inclui o nacional (ponto em aberto 2, pendente de decisão) | isHoliday, getHolidays | DEC-57; C-SIG-9; `dr-partc` C3 (linhas estaduais) | consensus | cited |
| `date.R7` | Uma UF com linha em espera levanta `unsupported` quando passada como `uf`, para qualquer data, feriados nacionais incluídos. A checagem da UF vem antes da data: `isHoliday("2026-02-30", { uf: "ES" })` levanta `unsupported`, não `false` (C-SIG-1). UFs em espera: ES, MS, RN, RS, RR, SE, TO (DEC-57) e AM, CE, PE (linhas em conflito, R9). Sem `uf`, o escopo nacional funciona | todas as funções com `uf` | DEC-57; DEC-70; C-ERR-1 | convention | - |
| `date.R8` | Sem `uf`, só o escopo nacional. `uf` é opção (C-SIG-9) | todas as funções com `uf` | C-SIG-9; DEC-72 | convention | - |
| `date.R9` | Linha que só a compilação secundária sustenta (`dr-partc`) sai como `consensus` e responde `true` (DEC-57). Linha que um texto lido **contradiz** (PE 06/03, CE 25/03, AM 08/12 como feriado estadual) responde `unsupported` até o conflito ser resolvido (DEC-48), e a UF inteira fica em espera (R7). GO e MT não têm linha de feriado estadual: respondem só os nacionais. `false` quer dizer "não é feriado nas linhas publicadas" | isHoliday, getHolidays | DEC-48; DEC-57 | convention | cited |
| `date.R10` | Feriado municipal fica fora. Ex.: 8/12 em Manaus, 24/06 em Pernambuco. Com `uf` = AM, toda chamada levanta `unsupported` enquanto a linha AM 08/12 em conflito estiver em espera (R7, R9) | isHoliday, getHolidays | DEC-58; ato da Câmara Municipal de Manaus (municipal) | convention | cited |
| `date.R11` | Páscoa pelo algoritmo anônimo gregoriano (Meeus/Jones/Butcher). Passos: a = ano mod 19; b = ano div 100; c = ano mod 100; d = b div 4; e = b mod 4; f = (b + 8) div 25; g = (b - f + 1) div 3; h = (19a + b - d - g + 15) mod 30; i = c div 4; k = c mod 4; l = (32 + 2e + 2i - h - k) mod 7; m = (a + 11h + 22l) div 451; mês = (h + l - 7m + 114) div 31; dia = ((h + l - 7m + 114) mod 31) + 1 | isHoliday, getHolidays (base de R4 e R12; linhas `easter`) | Convenção (sem fonte lida). Confere com 03/04/2026 e 04/06/2026 da compilação, C2, e com as Páscoas de 2024 a 2027 (casos). Ponto em aberto 9 | convention | unconfirmed |
| `date.R12` | Móveis a partir da Páscoa: Carnaval (terça) = Páscoa - 47 dias; Quarta de Cinzas = Páscoa - 46; Corpus Christi = Páscoa + 60. Usados só nas linhas do RJ (Carnaval, Corpus Christi) e do MA (Corpus Christi). Atenção (RJ): a Lei 11.002/2025 citada na ADI 7898 diz "primeira quinta-feira após decorridos sessenta dias do Domingo de Páscoa" — ler como Páscoa + 60 (04/06/2026) ou Páscoa + 67 (11/06/2026) precisa de decisão (ponto em aberto 8) | isHoliday, getHolidays (linhas RJ e MA) | `dr-partc` C2 (17/02/2026 e 04/06/2026); `dr-partc` C3 (RJ, MA); `stf-adi-7898` (`read`) | convention | cited |
| `date.R13` | SC: 25/11 é feriado. Se cai de segunda a sexta, passa para o domingo seguinte: esse domingo é o feriado, e 25/11 não é. Se cai no sábado ou no domingo, fica no próprio dia. Em 2026, 25/11 é quarta-feira e o feriado é 29/11. Pendente de decisão (ponto em aberto 3) | isHoliday, getHolidays (SC) | Lei 10.306/1996; Lei 13.408/2005; Lei 18.531/2022 (transferência); `dr-partc` C3 ("transfere automaticamente para o domingo subsequente") | consensus | cited |
| `date.R14` | Tabela de feriados: cada linha tem `uf` (ou `BR`), `rule`, `validFrom`, `validUntil`, `answer`, `name`, `source` e `status`. Uma data responde pelas linhas em vigor naquela data (limites incluídos; ausente = sem limite). Linha `not_holiday` não muda o resultado (dá `false`, como a ausência de linha). Linha `unsupported` põe a UF em espera (R7). Não há `asOf` (C-SIG-11) | isHoliday, getHolidays | DEC-73; DEC-74; C-SIG-11; `lei-14759-2023` art. 2 (vigência do 20/11) | convention | - |
| `date.R15` | `getHolidays(ano, { uf })` devolve `list<Holiday>`, um registro por linha `holiday` com data no ano e em vigor naquela data. `Holiday` = `{ date, name, scope }` (ver Funções). Com `uf`, entram os nacionais (`BR`) e os da UF. Ordem: por `date`, depois por `scope`, depois por `name` na ordem dos caracteres (C-NULL-2) | getHolidays | C-NULL-2; DEC-74 | convention | - |
| `date.R16` | Ano é inteiro de 1 a 9999. Fora disso, `getHolidays` levanta `invalid_argument`, depois de checar as opções: `getHolidays(0, { uf: "ES" })` levanta `unsupported` (R7, C-SIG-12). Não há limite inferior nos dados: linha sem `validFrom` vale em qualquer ano. Pendente de decisão (ponto em aberto 4) | getHolidays | C-SIG-10 (ano de quatro dígitos); DEC-74 | convention | - |
| `date.R17` | Dia útil é um dia de segunda a sexta que não é feriado no escopo: com `uf`, R6; sem ele, R8. Sábado e domingo nunca são dia útil. Data ruim dá `false` em isBusinessDay (C-SIG-1, DEC-260); as demais funções seguem R2 (DEC-262: sem trim) | isBusinessDay, addBusinessDays, subBusinessDays, differenceInBusinessDays | DEC-142; `dr-partc` C1 (contagem de dias úteis do CPC, indício de Tier 2; o CPC não está em `spec/evidence`) | convention | - |
| `date.R18` | `addBusinessDays(date, n)` devolve o n-ésimo dia útil estritamente depois de `date`. Com `n` = 0 devolve `date` sem mudança, qualquer que seja o dia da semana. `n` negativo levanta `invalid_argument`. Resultado antes de 0001-01-01 ou depois de 9999-12-31 levanta `out_of_range` | addBusinessDays | DEC-142; R17 | convention | - |
| `date.R19` | `subBusinessDays(date, n)` devolve o n-ésimo dia útil estritamente antes de `date`, com os mesmos limites e erros de R18 | subBusinessDays | DEC-142; R17 | convention | - |
| `date.R20` | `differenceInBusinessDays(startDate, endDate)` conta os dias úteis d com `startDate` < d ≤ `endDate`. Se `endDate` vier antes de `startDate`, o resultado é o negativo da contagem de dias úteis d com `endDate` < d ≤ `startDate`. Datas iguais dão 0. Ida e volta (C-SIG-3): `differenceInBusinessDays(d, addBusinessDays(d, n))` = n para n ≥ 0 | differenceInBusinessDays | DEC-142; R17, R18 | convention | - |
| `date.R21` | `convertToWords(value)` recebe uma data ISO `YYYY-MM-DD` que existe (C-SIG-10). Qualquer outro valor lança `invalid_input`, inclusive uma data impossível como `2024-04-31`, um valor sem zeros à esquerda como `2024-2-3`, e um ano fora de 1 a 9999 (R16) | convertToWords | C-SIG-10 | convention | - |
| `date.R22` | O resultado é `<dia> de <mês> de <ano>`, em minúsculas. O dia é "primeiro" para 1 e, nos outros casos, `number.convertToWords` do dia (number R4 a R9, masculino). O mês é o nome em minúsculas, de janeiro a dezembro. O ano é `number.convertToWords` do ano, então 2024 é "dois mil e vinte e quatro". A forma é convenção nossa (DEC-154): o primeiro dia leva o ordinal e todos os outros números são cardinais. Nenhuma fonte externa é citada para ela | convertToWords | `number.convertToWords`, DEC-154 | convention | - |

R1 (`docOnly`, não há entrada que a exercite) não tem caso em `contract.json`, e R21 e R22 também não (`date.convertToWords`; os casos vêm com a implementação dele).

## Tabela de feriados (DEC-73, DEC-74, R14)

Uma linha por regra de feriado. Cada linha diz em que data (`rule`) e em que UF (`uf`) ela vale, e o que a resposta é. A tabela é a fonte dos dados: `contract.json` tem a mesma tabela em `data.holidays`.

| Coluna | Significado |
|---|---|
| `uf` | Código da UF, ou `BR` para o escopo nacional |
| `rule` | `MM-DD` para data fixa; `easter+n` / `easter-n` para data móvel (R11, R12); `date.R13` para regra especial (SC); `hold` para UF em espera sem data |
| `validFrom`, `validUntil` | Primeiro e último dia em vigor (ISO, inclusivos; `-` aqui e `null` no contrato querem dizer ausente = sem limite). Ex.: 20/11 `BR` desde `2023-12-22` (Lei 14.759/2023 art. 2) |
| `answer` | `holiday`; `not_holiday` (explícita: ponto facultativo ou data que a lei nega); `unsupported` (linha em espera: a UF inteira levanta `unsupported`, R7) |
| `name` | Nome do feriado em português (é nome próprio). `-` (`null` no contrato) quando não há nome (linha em espera sem nome) |
| `source` | Id da fonte de `sources.json` com localização (`lei-662-1949 art. 1`), ou o nome da lei estadual (sem id, ponto em aberto 6), com `dr-partc` C3 quando a compilação a lista |
| `status` | `read`, `cited` ou `unconfirmed` (C-PROV-2). `read` só para o que está em `spec/evidence` |

Lei nova vira linha nova, não mudança de código. Uma data responde pelas linhas vigentes nessa data (C-SIG-11).

<!-- TABELA_DE_FERIADOS -->

| uf | rule | validFrom | validUntil | answer | name | source | status |
|---|---|---|---|---|---|---|---|
| BR | 01-01 | - | - | holiday | Confraternização Universal | lei-662-1949 art. 1 | read |
| BR | easter-2 | - | - | holiday | Sexta-feira Santa | dr-partc C1, C2 | cited |
| BR | 04-21 | - | - | holiday | Tiradentes | lei-662-1949 art. 1 | read |
| BR | 05-01 | - | - | holiday | Dia do Trabalho | lei-662-1949 art. 1 | read |
| BR | 09-07 | - | - | holiday | Independência do Brasil | lei-662-1949 art. 1 | read |
| BR | 10-12 | - | - | holiday | Nossa Senhora Aparecida | lei-6802-1980 art. 1 | read |
| BR | 11-02 | - | - | holiday | Finados | lei-662-1949 art. 1 | read |
| BR | 11-15 | - | - | holiday | Proclamação da República | lei-662-1949 art. 1 | read |
| BR | 11-20 | 2023-12-22 | - | holiday | Dia Nacional de Zumbi e da Consciência Negra | lei-14759-2023 art. 1 e art. 2 | read |
| BR | 12-25 | - | - | holiday | Natal | lei-662-1949 art. 1 | read |
| AC | 01-23 | - | - | holiday | Dia do Evangélico | lei estadual (número a conferir); dr-partc C3 | cited |
| AC | 03-08 | - | - | holiday | Dia da Mulher | lei estadual (número a conferir); dr-partc C3 | cited |
| AC | 06-15 | - | - | holiday | Aniversário do Acre | lei estadual (número a conferir); dr-partc C3 | cited |
| AC | 11-17 | - | - | holiday | Tratado de Petrópolis | lei estadual (número a conferir); dr-partc C3 | cited |
| AC | 09-05 | - | - | holiday | Dia da Amazônia | lei estadual (número a conferir); dr-partc C3 | cited |
| AL | 09-16 | - | - | holiday | Emancipação Política | Norma SAPL 3117; dr-partc C3 | cited |
| AL | 06-24 | - | - | holiday | São João | Norma SAPL 3363; dr-partc C3 | cited |
| AL | 06-29 | - | - | holiday | São Pedro | Norma SAPL 3364; dr-partc C3 | cited |
| AL | 11-30 | - | - | holiday | Dia do Evangélico | Lei 7.530/2013 ou 7.541/2013; dr-partc C3 | unconfirmed |
| AL | 12-08 | - | - | not_holiday | Ponto facultativo estadual | dr-partc C3 | cited |
| AM | 09-05 | - | - | holiday | Elevação do Amazonas à Província | Norma SAPL 8919; dr-partc C3 | cited |
| AM | 12-08 | - | - | unsupported | Imaculada Conceição | dr-partc C3; ato da Câmara de Manaus (municipal, DEC-58) | unconfirmed |
| AP | 03-19 | - | - | holiday | São José | lei estadual (número ausente no texto); dr-partc C3 | cited |
| AP | 10-05 | - | - | holiday | Criação do Estado | dr-partc C3 | unconfirmed |
| AP | 07-25 | - | - | not_holiday | São Tiago (não é feriado) | STF ADI 4820 (read: Lei 1.696/2012 inconstitucional); Lei 2.430/2019 (não consta na ADI) | cited |
| BA | 07-02 | - | - | holiday | Independência da Bahia | Constituição estadual, art. 6 §3; dr-partc C3 | unconfirmed |
| BA | 06-23 | - | - | not_holiday | Ponto facultativo estadual | dr-partc C3 | cited |
| BA | 06-24 | - | - | not_holiday | Ponto facultativo estadual | dr-partc C3 | cited |
| CE | 03-25 | - | - | unsupported | Abolição da Escravidão | EC 73/2011 art. 18; dr-partc C3 | unconfirmed |
| CE | 03-19 | - | - | holiday | São José | Constituição estadual, art. 18 par. único; dr-partc C3 | unconfirmed |
| CE | 08-15 | - | - | not_holiday | Ponto facultativo estadual | dr-partc C3 | cited |
| DF | 04-21 | - | - | holiday | Fundação de Brasília | Lei Distrital 72/1989; dr-partc C3 | cited |
| DF | 11-30 | - | - | holiday | Dia do Evangélico | Lei Distrital 963/1995; dr-partc C3 | cited |
| ES | hold | - | - | unsupported | Nossa Senhora da Penha | Lei 11.010/2019 (lead, data não confirmada) | unconfirmed |
| MA | 07-28 | - | - | holiday | Adesão do Maranhão à Independência | Lei 2.457/1964; dr-partc C3 | cited |
| MA | easter+60 | - | - | holiday | Corpus Christi | Lei 11.539/2021; dr-partc C3 | cited |
| MG | 04-21 | - | - | holiday | Data Magna de Minas Gerais | dr-partc C3 (lei não encontrada) | unconfirmed |
| MS | 10-11 | - | - | unsupported | Criação do Estado de Mato Grosso do Sul | dr-partc C3 (número da lei não consta) | cited |
| PA | 08-15 | - | - | holiday | Adesão do Grão-Pará à Independência | Lei 5.999/1996; dr-partc C3 | unconfirmed |
| PB | 08-05 | - | - | holiday | Fundação da Paraíba | Norma SAPL 11988; dr-partc C3 | cited |
| PE | 03-06 | - | - | unsupported | Revolução Pernambucana | Lei 13.386/2007 e Lei 16.241/2017; dr-partc C3 | unconfirmed |
| PI | 10-19 | - | - | holiday | Dia do Piauí | Norma SAPL 5849; dr-partc C3 | cited |
| PR | 12-19 | - | - | not_holiday | Dia 19 de dezembro (não é feriado) | Lei 18.384/2014 art. 1; dr-partc C3 | cited |
| RJ | 04-23 | - | - | holiday | São Jorge | Lei 5.198/2008; dr-partc C3 | cited |
| RJ | easter-47 | - | - | holiday | Carnaval (terça-feira) | Lei 5.243/2008 (não consta em ADI 7898); dr-partc C3 | cited |
| RJ | easter+60 | - | - | holiday | Corpus Christi | Lei 11.002/2025 (ementa da ADI grafa 2015; vigência na publicação, data não lida); STF ADI 7898 (read; texto diz primeira quinta após 60 dias); dr-partc C3 | cited |
| RN | 10-03 | - | - | unsupported | Mártires de Cunhaú e Uruaçu | Lei 8.913/2006 (lead); dr-partc C3 | cited |
| RS | 09-20 | - | - | unsupported | Revolução Farroupilha | Constituição estadual (lead); dr-partc C3 | cited |
| RO | 01-04 | - | - | holiday | Criação do Estado de Rondônia | Norma SAPL 4958; dr-partc C3 | cited |
| RO | 06-18 | - | - | not_holiday | Dia do Evangélico (não é feriado) | STF ADI 3940 (read: inconstitucional Lei 1.026/2001, sem nomear 18/06 nem Dia do Evangélico); dr-partc C3 | cited |
| RR | 10-05 | - | - | unsupported | Criação do Estado de Roraima | Constituição estadual (lead, número não recuperado); dr-partc C3 | unconfirmed |
| SC | 08-11 | - | - | holiday | Criação da Capitania de Santa Catarina | Lei 12.906/2004; dr-partc C3 | cited |
| SC | date.R13 | - | - | holiday | Dia de Santa Catarina de Alexandria | Lei 10.306/1996; Lei 13.408/2005; Lei 18.531/2022; dr-partc C3 | cited |
| SE | 07-08 | - | - | unsupported | Emancipação Política de Sergipe | dr-partc C3 (lei não lida) | unconfirmed |
| SP | 07-09 | - | - | holiday | Revolução Constitucionalista de 1932 | Lei 9.497/1997; dr-partc C3 | cited |
| TO | 05-10 | - | - | unsupported | Criação do Estado do Tocantins | Lei 098/1989 (lead); dr-partc C3 | cited |
| TO | 09-08 | - | - | unsupported | Nossa Senhora da Natividade | Lei 627/1993 (lead); dr-partc C3 (só blog) | unconfirmed |
| TO | 03-18 | - | - | unsupported | - | Lei 960/1998 (lead, não confirmada) | unconfirmed |

<!-- /TABELA_DE_FERIADOS -->

Notas sobre a tabela:
- **Pontos facultativos** (ex.: Carnaval federal, Corpus Christi federal, 24/12 à tarde) não são linhas: não são feriados, e `isHoliday` dá `false` (R5).
- **Linhas `not_holiday`** registram uma data que alguém poderia tomar por feriado: 08/12 em AL, 25/07 em AP (ADI 4820), 19/12 no PR (Lei 18.384/2014), 18/06 em RO (ADI 3940). Não mudam a resposta, que já é `false`.
- **GO e MT** não têm linha de feriado estadual. GO: Lei 20.756/2020 lista 19/03, 26/07 e 24/10 só como pontos facultativos. MT: Lei 7.879/2002 não foi lida (ponto em aberto 6).
- **20/11 nas UFs** (AM, AP, RJ, SP): o feriado nacional já cobre a data a partir de 2024. As linhas estaduais de 20/11 não entram como linha de UF (ponto em aberto 7).
- **Mesmo dia, dois escopos:** MG e DF têm feriado estadual em 21/04, que é também o nacional (Tiradentes). Ambos entram: `getHolidays` lista as duas linhas, com `scope` `BR` e com a UF (ponto em aberto 5).

Linhas fora da tabela (não são linhas, e a UF continua respondendo como as demais):
- **AC 20/01** ("Dia do Católico"): `dr-partc` dá 20/01 e outra fonte 22/01. Fora até a data ser confirmada (ponto em aberto 7).
- **DF Corpus Christi:** fontes divergem. Fora (ponto em aberto 7).
- **MA 08/03** (Lei 12.800/2026): só em PDF parcial, não consta em `dr-partc`. Fora até o texto completo (ponto em aberto 7).
- **AP 15/05** (Cabralzinho, Lei 2.213/2017): não consta em `dr-partc`, e o texto não está em `spec/evidence`. Fora (ponto em aberto 7).
- **Municipais** (DEC-58): MA 08/12 (só em blog), PE 24/06 (São João, feriado municipal em várias cidades), GO 20/07/2026 (data do município de Goiás, movida por Lei 10.935/2026). Fora. AM 08/12 é a única linha municipal que entra, como `unsupported` por conflito (R9).

## Casos de borda

- `isHoliday("2026-02-30")`: `false` (R2). `isHoliday("2026-2-3")`: `false` (R2). `isHoliday("2026-12-25T00:00")`: `false` (R1, R2).
- `isHoliday("2026-12-25")` sem `uf`: `true` (R3, R8).
- `isHoliday("2026-12-25", { uf: "SP" })`: `true` (R3, R6). `{ uf: "sp" }` e `{ uf: " SP " }` valem como SP (C-NORM-2, C-NORM-9).
- `isHoliday("2026-04-03")` sem `uf`: `true`. Sexta-feira Santa, `consensus` (R4, pendente de decisão 1).
- `isHoliday("2026-04-05")` sem `uf`: `false`. Domingo de Páscoa não é feriado (R4 só marca a sexta).
- `isHoliday("2026-02-17")` sem `uf`: `false`. Carnaval é ponto facultativo federal (R5).
- `isHoliday("2026-02-17", { uf: "RJ" })`: `true`. Terça de Carnaval é lei estadual RJ (R6, R12).
- `isHoliday("2026-06-04")` sem `uf`: `false` (R5). Com `"RJ"`: `true` (R12). Com `"MT"`: `false` (MT sem linha).
- `isHoliday("2026-10-28")` sem `uf`: `false`. Dia do Servidor Público federal, ponto facultativo de 2026 (R5; Portaria MGI 11.460/2025 art. 1 XIII). Nota: `dr-partc` C2 cita transferência posterior para 30/10 pela Portaria MGI 8.821/2026 (não salva em `spec/evidence`).
- `isHoliday("2023-11-20")` sem `uf`: `false`. `isHoliday("2024-11-20")` sem `uf`: `true`. A Lei 14.759/2023 vale desde 2023-12-22 (R3, R14).
- `isHoliday("2026-07-25", { uf: "AP" })`: `false`. São Tiago não é feriado (AP, `not_holiday`; ADI 4820 `read` derruba Lei 1.696/2012; Lei 2.430/2019 não consta no texto da ADI).
- `isHoliday("2026-06-18", { uf: "RO" })`: `false`. Dia do Evangélico não é feriado em RO (ADI 3940 `read` derruba Lei 1.026/2001, mas a página do STF não nomeia 18/06 nem Dia do Evangélico).
- `isHoliday("2026-12-19", { uf: "PR" })`: `false`. Lei 18.384/2014.
- `isHoliday("2026-11-25", { uf: "SC" })`: `false`. 25/11/2026 é quarta-feira e passa para o domingo seguinte (R13).
- `isHoliday("2026-11-29", { uf: "SC" })`: `true`, pendente de decisão 3: o feriado de SC é o domingo seguinte (R13).
- `isHoliday("2028-11-25", { uf: "SC" })`: `true`. 25/11/2028 é sábado e não passa (R13).
- `isHoliday("2026-12-08", { uf: "AM" })`: `unsupported` (R7, R9, R10). AM está em espera pela linha em conflito 08/12. Municipal fica fora.
- `isHoliday("2026-07-02", { uf: "BA" })`: `true`, `consensus` (R9, DEC-57). Status `unconfirmed`.
- `isHoliday("2026-06-23", { uf: "BA" })`: `false`. Ponto facultativo estadual (BA).
- `isHoliday("2026-03-19", { uf: "CE" })`: `unsupported`. CE está em espera pela linha em conflito 25/03 (R7, R9).
- `isHoliday("2026-03-06", { uf: "PE" })`: `unsupported`. PE está em espera pela linha em conflito 06/03 (R9).
- `isHoliday("2026-07-08", { uf: "SE" })`: `unsupported` (R7, UF em espera).
- `isHoliday("2026-12-25", { uf: "ES" })`: `unsupported`. A espera cobre a UF inteira, feriados nacionais incluídos (R7).
- `isHoliday("2026-02-30", { uf: "ES" })`: `unsupported`. A UF é checada antes da data (R7).
- `isHoliday("2026-12-25", { uf: "XX" })`: `invalid_argument` (C-NORM-9). `isHoliday("2026-12-25", { state: "SP" })`: `invalid_argument` (C-OPT-1).
- `getHolidays(2026, { uf: "ES" })`: `unsupported` (R7). `getHolidays(0)` e `getHolidays(10000)`: `invalid_argument` (R16).

## Exemplos

Os casos completos, com fonte e regras de cada um, estão em `contract.json` (campo `cases`). Esta tabela mostra os principais.

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `2026-01-01` (sem UF) | isHoliday | true | R3 | official | `lei-662-1949` art. 1 |
| `2026-04-03` (sem UF) | isHoliday | true | R4 | secondary | `dr-partc` C2 (Sexta-feira Santa, 03/04/2026) |
| `2025-04-18` (sem UF) | isHoliday | true | R4, R11 | derived | Páscoa de 2025 (20/04) menos 2 dias |
| `2026-04-05` (Páscoa de 2026, sem UF) | isHoliday | false | R11 | derived | Algoritmo R11; confere com `dr-partc` C2 |
| `2026-02-17` (sem UF) | isHoliday | false | R5 | secondary | `dr-partc` C2 (ponto facultativo) |
| `2026-02-17` (RJ) | isHoliday | true | R6, R12 | secondary | `dr-partc` C3 (RJ, Lei 5.243/2008) |
| `2026-06-04` (RJ) | isHoliday | true | R12 | secondary | `dr-partc` C3 (RJ, Lei 11.002/2025; ADI 7898 `read`, ambiguidade Páscoa+60 vs +67 em aberto) |
| `2023-11-20` (sem UF) | isHoliday | false | R3, R14 | official | `lei-14759-2023` art. 2 |
| `2024-11-20` (sem UF) | isHoliday | true | R3, R14 | official | `lei-14759-2023` art. 2 |
| `2026-07-25` (AP) | isHoliday | false | R6 | cited | ADI 4820 (`read`: Lei 1.696/2012 inconstitucional); Lei 2.430/2019 (não consta na ADI) |
| `2026-12-19` (PR) | isHoliday | false | R6 | cited | Lei 18.384/2014 |
| `2026-11-25` (SC) | isHoliday | false | R13 | derived | Quarta-feira; passa para 29/11 (domingo) |
| `2026-11-29` (SC) | isHoliday | true | R13 | derived | Domingo seguinte a 25/11 (pendente de decisão 3) |
| `2026-12-22` | isBusinessDay | true | R17 | derived | Terça-feira, não é feriado |
| `2026-12-26` | isBusinessDay | false | R17 | derived | Sábado |
| `2026-12-25` | isBusinessDay | false | R3, R17 | derived | Sexta-feira, feriado nacional |
| `addBusinessDays("2026-12-24", 1)` | addBusinessDays | `2026-12-28` | R18, R3, R17 | derived | 25/12 é feriado; 26/12 e 27/12 são fim de semana |
| `subBusinessDays("2026-12-28", 1)` | subBusinessDays | `2026-12-24` | R19, R3, R17 | derived | Espelho da linha acima |
| `differenceInBusinessDays("2026-12-24", "2026-12-28")` | differenceInBusinessDays | 1 | R20, R17 | derived | Só 28/12 é dia útil em (24/12, 28/12] |
| `addBusinessDays("2026-12-24", -1)` | addBusinessDays | erro `invalid_argument` | R18 | convenção | C-SIG-6 |
| `2026-12-25` (SP) | isHoliday | true | R3, R6 | official | `lei-662-1949` art. 1 |
| `2026-12-25` (ES) | isHoliday | unsupported | R7 | convention | DEC-57, DEC-70: a espera cobre a UF inteira |
| `2026-02-30` | isHoliday | false | R2 | convention | C-SIG-1 |
| `2026-12-25` (XX) | isHoliday | invalid_argument | C-NORM-9 | convention | UF desconhecida |
| `getHolidays(2026)` | getHolidays | 10 itens, `scope` `BR` | R3, R4, R15 | secondary | `dr-partc` C2 (calendário federal de 2026) |
| `getHolidays(2026, { uf: "SP" })` | getHolidays | 11 itens (inclui 09/07 `SP`) | R6, R15 | secondary | `dr-partc` C2 e C3 (SP) |
| `getHolidays(2024)` | getHolidays | 10 itens (inclui 20/11) | R3, R11, R14 | derived | Regras R3, R11 e a vigência do 20/11 |
| `getHolidays(2023)` | getHolidays | 9 itens (sem 20/11) | R3, R14 | official | `lei-14759-2023` art. 2 |
| `getHolidays(2026, { uf: "ES" })` | getHolidays | unsupported | R7 | convention | DEC-57 |
| `getHolidays(0)` | getHolidays | invalid_argument | R16 | convention | C-SIG-10 |
| `getHolidays(0, { uf: "ES" })` | getHolidays | unsupported | R7, R16 | convention | C-SIG-12 |
| `"2024-01-01"` | convertToWords | `"primeiro de janeiro de dois mil e vinte e quatro"` | R22 | convention | DEC-154 |
| `"2024-03-02"` | convertToWords | `"dois de março de dois mil e vinte e quatro"` | R22 | convention | DEC-154 |
| `"2024-04-31"` | convertToWords | erro `invalid_input` | R21 | convention | C-SIG-10 |

Tipos de caso: `official` vem de texto de lei Tier 1 lido em `spec/evidence`. `secondary` vem da compilação `dr-partc` (Tier 2), ou de lei citada por ela. `derived` foi calculado pelas regras (R11, R12, R13). `convention` é escolha desta spec (C-PROV-3). Nenhum caso depende de texto parcial como única fonte.

## Pontos em aberto

Cada decisão traz a recomendação, que é o que o documento já aplica. Fica `pendente de decisão (DEC-88)` até um humano decidir. Mudar a opção muda as linhas e casos indicados, na mesma mudança.

1. **Sexta-feira Santa (R4). Pendente de decisão (DEC-88).** Opções: (a) feriado nacional, pela prática federal (Portaria MGI 11.460/2025, `dr-partc` C2) e pela contagem de dias úteis do CPC (`dr-partc` C1); (b) feriado religioso municipal, como diz a Lei 9.093/1995 art. 2, fora do escopo nacional. **Recomendação: (a)**, com `consensus` e `cited`, porque o calendário federal de 2026 a lista. O único texto de lei lido aponta para (b), e isso fica registrado.
2. **O escopo UF inclui o nacional (R6). Pendente de decisão (DEC-88).** Opções: (a) sim, `isHoliday` com `uf` inclui 25/12; (b) não, só a linha da UF. Nenhuma fonte diz isso. **Recomendação: (a)**, porque todo feriado nacional é feriado em toda UF, e a lista por UF (`getHolidays`) fica completa.
3. **Exibição de SC 25/11 (R13). Pendente de decisão (DEC-88).** Opções: (a) o feriado é o domingo seguinte (`isHoliday` do domingo dá `true`, 25/11 dá `false`, e `getHolidays` lista o domingo); (b) 25/11 continua feriado, e o domingo não aparece. A diferença também aparece em dia útil: com (a), 25/11 de segunda a sexta é dia útil; com (b), não. **Recomendação: (a)**. A compilação diz que a data "transfere automaticamente para o domingo subsequente", o que é (a).
4. **Faixa de anos (R16). Pendente de decisão (DEC-88).** Nenhuma fonte dá faixa. Opções: (a) 1 a 9999, com cada linha valendo a partir do seu `validFrom`; (b) limitar a 2026, o único calendário lido. **Recomendação: (a)**. Linhas sem `validFrom` valem em qualquer ano, o que é errado antes de 1949 para os feriados federais: a fixação do início (Lei 662/1949 art. 4 e Lei 6.802/1980 art. 2) fica como próximo passo, com a data de publicação do DOU.
5. **Coluna `name` e registro `Holiday` (R15). Pendente de decisão (DEC-88).** Opções: (a) coluna `name` na tabela, com o nome em português; (b) tabela de nomes à parte, por `uf` e `rule`. **Recomendação: (a)**: uma linha tem uma só regra e um só nome, e a tabela fica num lugar. Isto adiciona uma oitava coluna à tabela de DEC-73.
6. **Textos de lei estadual (DEC-75). Pendente de decisão (DEC-88).** Nenhum texto de lei estadual está em `spec/evidence`, e as fontes de `sources.json` não cobrem os portais. Opções: (a) manter a situação `read` das notas anteriores, sem prova no repositório; (b) baixar e vendorizar os textos (ids novos em `sources.json`) e só então marcar `read`. **Recomendação: (b)**, e enquanto isso `cited`. A regra do brief é `read` só com texto em `spec/evidence`. Também pendente: ids para as leis estaduais na tabela.
7. **Linhas fora da tabela e 20/11 estadual. Pendente de decisão (DEC-88).** Fora: AC 20/01, DF Corpus Christi, MA 08/03, AP 15/05 (lista acima). E os 20/11 estaduais de AM, AP, RJ e SP, que coincidem com o feriado nacional a partir de 2024. **Recomendação:** deixar as linhas fora até o texto ser lido. O efeito: antes de 2024, `isHoliday("2023-11-20", { uf: "RJ" })` dá `false`, embora a Lei 4.007/2002 (RJ, `dr-partc` C3) possa dar `true`. Essa lacuna fica registrada.
8. **Lei 11.002/2025 (RJ, Corpus Christi). Pendente de decisão (DEC-88).** A ADI 7898 (`read`) cita o art. 2 ("entra em vigor na data de sua publicação"), mas não informa a data de publicação, então `validFrom` segue vazio. A ementa grafa "11.002/2015" por erro; o corpo cita 22/10/2025. O art. 1 diz "primeira quinta-feira após decorridos sessenta dias do Domingo de Páscoa": em 2026, Páscoa + 60 é quinta-feira (04/06), então "primeira quinta após decorridos 60 dias" pode significar 04/06 ou 11/06 (Páscoa + 67). Precisa de decisão humana. Até lá, mantém-se Páscoa + 60.
9. **Algoritmo da Páscoa (R11). Ponto em aberto, sem decisão.** Nenhuma fonte lida define a Páscoa. O algoritmo é escolha nossa. Ele confere com 03/04/2026 e 04/06/2026 (`dr-partc` C2) e com as Páscoas de 2024 a 2027 (datas conhecidas, sem fonte lida). Falta uma fonte citável ou vetores de um documento oficial.
10. **`date.convertToWords` (DEC-146, DEC-154).** Escrita como auxiliar de convenção (DEC-150), construída sobre `number.convertToWords` (R21, R22). Recebe uma data ISO (C-SIG-10, DEC-71). A forma é convenção nossa, e nenhuma fonte externa a fixa, então não reivindica proveniência além de convenção. Os casos de contrato vêm com a implementação. Se uma fonte que imprima a forma for encontrada, o auxiliar pode ser reclassificado.
11. **Proveniência de `isHoliday` e `getHolidays`.** `consensus`, com status `cited`: o pior entre as regras normativas (C-PROV-1, DEC-49). A linha RJ e a Sexta-feira Santa são o motivo. Quando as linhas em `consensus` forem lidas, a função pode subir.
12. **Estados em espera (DEC-57, DEC-48).** ES, MS, RN, RS, RR, SE e TO têm linhas em espera (leads). AM, CE e PE estão em espera pelas linhas em conflito. Nenhuma entra no motor enquanto a espera durar. Resolver um conflito libera a UF.
