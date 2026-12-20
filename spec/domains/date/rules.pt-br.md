# Datas e feriados (`date`)

> Proveniência: **consensus** · Status da fonte: **cited** · Família: `calendar` · Catálogo: `date.isHoliday`; `date.isBusinessDay`, `date.addBusinessDays`, `date.subBusinessDays`, `date.differenceInBusinessDays`, `date.getHolidays` (ainda não entregues); `date.convertToWords` (ver ponto em aberto 7) · Status: ship (DEC-57, DEC-58)
>
> O catálogo marca as funções `date` como `consensus` (DEC-49). A proveniência é `consensus`, porque C-PROV-1 dá a pior proveniência entre as regras normativas. As linhas estaduais fora de SP, RJ, PR, AP, RO e GO e a Sexta-feira Santa são `consensus` (DEC-57). Ponto em aberto 12.
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

Diz se um dia do calendário é feriado no Brasil. Há dois escopos. O nacional tem nove datas fixas e a Sexta-feira Santa. O estadual vale por UF, e só para as UFs com linha na tabela. Feriado municipal fica fora (DEC-58). A função trata um dia do calendário: não lê hora nem fuso.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `lei-662-1949` | Lei 662/1949, com a redação da Lei 10.607/2002 | 1 | art. 1 | cited | Sete datas fixas: 1/1, 21/4, 1/5, 7/9, 2/11, 15/11, 25/12. Texto citado em `dr-partc` C1. A busca no Planalto deu timeout, então o texto não foi lido. Ponto em aberto 13 |
| `lei-6802-1980` | Lei 6.802/1980 | 1 | sem artigo: `dr-partc` C1 item 2 | cited | 12/10 (Nossa Senhora Aparecida). Texto não lido |
| `lei-14759-2023` | Lei 14.759/2023 | 1 | `dr-partc` C1 item 3 | cited | 20/11 (Consciência Negra) como feriado nacional. Texto não lido. Nenhuma fonte que temos dá a data de vigência. Ponto em aberto 2 |
| `lei-9093-1995` | Lei 9.093/1995, art. 1 (I a III) e art. 2 | 1 | art. 1 I-III; art. 2 | cited | Art. 1: feriados civis (lei federal, data magna estadual, centenário municipal). Art. 2: até quatro feriados religiosos municipais, incluída a Sexta-feira da Paixão. Citar o texto do Planalto, não a cópia do Senado. Ponto em aberto 1 |
| `mgi-portaria-11460-2025` | Portaria MGI 11.460/2025 (ainda não está em `sources.json`) | 1 | via `dr-partc` C2 | cited | Calendário federal de 2026: feriados e pontos facultativos da administração federal. Texto não lido: o link do DOU está morto |
| `dr-partc` | Compilação secundária de pesquisa (dez. 2026), Parte C feriados | 2 | Parte C | read | Cita as leis estaduais, as decisões do STF e a tabela de 2026. Cada linha estadual abaixo tem a sua lei |
| `stf-adi-7898`, `stf-adi-4820`, `stf-adi-3940` | ADI 7898 (RJ), ADI 4820 (AP), ADI 3940 (RO) (ainda não estão em `sources.json`) | 1 | via `dr-partc` C3 | cited | O portal do STF deu 403 ao nosso cliente. Nenhuma decisão foi lida no texto integral |

Leis estaduais não têm id em `sources.json`. A tabela nomeia cada uma pela sua lei, ato ou portal legislativo.

O que as fontes **não** resolvem:
- a data de vigência da Lei 14.759/2023 e da Lei 11.002/2025 (RJ);
- se a Sexta-feira Santa é feriado nacional por lei (R4);
- o texto consolidado da maioria das leis estaduais.

Citações erradas, não readicionar:
- Lei 9.093/1995 art. 2 como base de feriado nacional. Esse artigo trata de feriados religiosos municipais.
- Lei 12.519/2011 para 20/11. É "Dia Nacional", não feriado.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `date.isHoliday` | predicate | `(data, uf?: string) -> bool` | nenhuma. O escopo vem do argumento `uf` | `invalid_argument` (UF desconhecida ou data inválida, ponto em aberto 4), `unsupported` (UF em espera, R7), `unsupported` (data em conflito, R9) |
| `date.isBusinessDay` | predicate | `(data, uf?: string) -> bool` | nenhuma | ainda não entregue. Assinatura proposta a partir dos holds de DEC-57 |
| `date.addBusinessDays` | calendar | `(data, n: int, uf?: string) -> data` | nenhuma | ainda não entregue. Assinatura proposta a partir dos holds de DEC-57 |
| `date.subBusinessDays` | calendar | `(data, n: int, uf?: string) -> data` | nenhuma | ainda não entregue. Assinatura proposta a partir dos holds de DEC-57 |
| `date.differenceInBusinessDays` | calendar | `(de: data, ate: data, uf?: string) -> int` | nenhuma | ainda não entregue. Assinatura proposta a partir dos holds de DEC-57 |
| `date.getHolidays` | list | `(ano: int, uf?: string) -> lista de feriados` | nenhuma | ainda não entregue. O catálogo diz `list`, a convenção põe `getHolidays` em `lookup` (ponto em aberto 6) |
| `date.convertToWords` | convert | não definida aqui | - | Entrada do catálogo parece errada (ponto em aberto 7) |

"data" é o tipo de data por linguagem, ainda não decidido (ponto em aberto 3). Os tipos de retorno seguem a tabela de tipos de C-SIG (seção 1).

## Normalização

- **Data:** um dia do calendário gregoriano (ano, mês, dia), sem hora e sem fuso (R1). Tipo por linguagem: ponto em aberto 3.
- **UF:** duas letras ASCII, sem diferença de maiúscula, com trim (C-NORM-9). UF desconhecida: `invalid_argument`.
- Sem separadores, sem alfabeto e sem máscara de exibição. Data não é identificador.
- Anos: nenhuma fonte dá uma faixa de anos. Ponto em aberto 2.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `date.R1` | A função avalia um dia do calendário. Hora e fuso não entram. Quem chama reduz o instante ao dia local antes | todas | Convenção (sem fonte) | convention | - |
| `date.R2` | Data que não existe (ex.: 30/02) levanta `invalid_argument`. Contraria a regra de predicado de C-SIG (valor ruim vira `false`). Ponto em aberto 4 | isHoliday e demais com data | C-ERR-1 (`date` em `invalid_argument`) | convention | - |
| `date.R3` | Feriados nacionais fixos: 1/1, 21/4, 1/5, 7/9, 12/10, 2/11, 15/11, 20/11 e 25/12. Escopo nacional (sem `uf`), e também com `uf` (R6) | isHoliday, isBusinessDay, getHolidays | `lei-662-1949` art. 1 (1/1, 21/4, 1/5, 7/9, 2/11, 15/11, 25/12); `lei-6802-1980` (12/10); `lei-14759-2023` (20/11). Vigência de 20/11: ponto em aberto 2 | official | cited |
| `date.R4` | Sexta-feira Santa é feriado nacional: Páscoa menos 2 dias. Base: prática federal (Portarias do MGI e contagem de dias úteis no CPC), segundo `dr-partc` C1. Não é feriado nacional por lei lida: `lei-9093-1995` art. 2 a trata como feriado religioso municipal. Ponto em aberto 1 | isHoliday, isBusinessDay, getHolidays | `dr-partc` C1 e C2 (03/04/2026); `lei-9093-1995` art. 2 | consensus | cited |
| `date.R5` | Fora do escopo nacional, não são feriados: Carnaval (segunda e terça), Quarta-feira de Cinzas, Corpus Christi, Véspera de Tiradentes, 24/12 e 31/12 à tarde, Dia do Servidor e demais pontos facultativos federais. `isHoliday` sem `uf` devolve `false` para eles | isHoliday | `dr-partc` C1 e C2; `mgi-portaria-11460-2025` (via `dr-partc`) | official | cited |
| `date.R6` | Com `uf`, a resposta é `true` se a data for feriado nacional (R3, R4) ou cair em linha confirmada da UF. Caso contrário, `false`. Proposta: escopo UF inclui o nacional (ponto em aberto 5) | isHoliday | DEC-57; C-SIG-9; `dr-partc` C3 | por linha (ver tabela) | cited |
| `date.R7` | UF em espera (ES, MS, RN, RS, RR, SE, TO): com essa UF, a função levanta `unsupported` para qualquer data, inclusive 25/12. Sem `uf`, o escopo nacional funciona | isHoliday (e os demais com `uf`) | DEC-57; holds do catálogo; C-ERR-1 | convention (decisão DEC-57) | - |
| `date.R8` | Sem `uf`, só o escopo nacional. `uf` é argumento opcional de posição (ponto em aberto 6) | isHoliday | C-SIG-9 | convention | - |
| `date.R9` | Linhas apoiadas só na compilação secundária (`dr-partc`, Tier 2) ou num texto que não lemos por inteiro saem como `consensus` (DEC-57) e respondem `true`. Linhas em que um texto que lemos **contradiz** a compilação secundária (PE 06/03, CE 25/03, AM 08/12 como feriado estadual) levantam `unsupported` para essa data até o conflito ser resolvido (DEC-48). Uma UF sem linha em nenhuma fonte (MT) responde só os feriados nacionais. `false` quer dizer "não é feriado nas linhas publicadas" | isHoliday | DEC-48; DEC-57 | convention | cited |
| `date.R10` | Feriado municipal fica fora. Ex.: 8/12 em Manaus. Com `uf` = AM, 8/12 não é `false` pelo municipal: vai pela linha AM em conflito, que levanta `unsupported` (R9) | isHoliday | DEC-58; base de atos da Câmara Municipal de Manaus | convention | cited |
| `date.R11` | Páscoa pelo algoritmo anônimo gregoriano (Meeus/Jones/Butcher). Passos: a = ano mod 19; b = ano div 100; c = ano mod 100; d = b div 4; e = b mod 4; f = (b + 8) div 25; g = (b - f + 1) div 3; h = (19a + b - d - g + 15) mod 30; i = c div 4; k = c mod 4; l = (32 + 2e + 2i - h - k) mod 7; m = (a + 11h + 22l) div 451; mês = (h + l - 7m + 114) div 31; dia = ((h + l - 7m + 114) mod 31) + 1 | Base para R4, R12 | Nenhuma fonte lida. Confere com 03/04/2026 e 04/06/2026 de `dr-partc` C2. Ponto em aberto 8 | convention | unconfirmed |
| `date.R12` | Móveis a partir da Páscoa: Carnaval (terça) = Páscoa - 47 dias; Quarta de Cinzas = Páscoa - 46; Corpus Christi = Páscoa + 60. Usados só nas linhas estaduais de RJ (Carnaval, Corpus Christi) e MA (Corpus Christi) | isHoliday (linhas RJ e MA) | `dr-partc` C2 (17/02/2026 e 04/06/2026) | convention | cited |
| `date.R13` | SC: 25/11 passa para o domingo seguinte quando cai em dia útil. Em 2026, 25/11 é quarta-feira; o domingo seguinte é 29/11. Ponto em aberto 9 | isHoliday (SC) | Lei 13.408/2005 ("transfers to Sunday") e Lei 18.531/2022 (texto consolidado lido); `dr-partc` C3 ("transfere automaticamente para o domingo subsequente") | official | cited |

### Tabela das UFs (escopo estadual, R6 a R9)

Cada linha tem a sua lei ou o seu ato e a sua situação. "read" quer dizer que lemos o texto (quando o acesso permitiu). "cited" quer dizer que só uma fonte secundária cita o ato; não lemos o texto. "unconfirmed" quer dizer que nenhum texto que lemos confirma; pelo DEC-57 a linha sai mesmo assim como `consensus` quando a compilação secundária a lista, salvo as três linhas em conflito do R9, que levantam `unsupported`. Feriados nacionais que também caem na UF (20/11) aparecem só como referência: o escopo nacional já os traz.

| UF | Data | Feriado | Lei ou ato | Situação | Fonte |
|---|---|---|---|---|---|
| AC | 23/01 | Dia do Evangélico | Lei estadual (número a conferir) | read (TLS não verificado) | Portal de leis do AC |
| AC | 08/03 | Dia da Mulher | idem | read (TLS não verificado) | Portal de leis do AC |
| AC | 15/06 | Aniversário do Acre (data magna) | idem | read (TLS não verificado) | Portal de leis do AC |
| AC | 17/11 | Tratado de Petrópolis | idem | read (TLS não verificado) | Portal de leis do AC |
| AC | 05/09 | Dia da Amazônia | idem | read (TLS não verificado) | Portal de leis do AC |
| AC | 20/01 | "Dia do Católico": redação incerta; `dr-partc` diz 20/01 e a outra fonte 22/01 | Lei 3.137/2016 (citada em `dr-partc`) | unconfirmed | Portal de leis do AC; `dr-partc` C3 |
| AL | 16/09 | Emancipação Política | Norma SAPL 3117 | read | Base legislativa de AL (SAPL) |
| AL | 24/06 | São João | Norma SAPL 3363 | read | Base legislativa de AL (SAPL) |
| AL | 29/06 | São Pedro | Norma SAPL 3364 | read | Base legislativa de AL (SAPL) |
| AL | 30/11 | Dia do Evangélico | Lei 7.530/2013 ou 7.541/2013 (`dr-partc`) | unconfirmed | `dr-partc` C3 |
| AL | 08/12 | Ponto facultativo estadual: não é feriado | `dr-partc` C3 | cited | - |
| AM | 05/09 | Elevação do Amazonas à Província | Norma SAPL 8919 | read | Base legislativa de AM (SAPL) |
| AM | 20/11 | Consciência Negra (também nacional) | Norma SAPL 2873 | read | Base legislativa de AM (SAPL) |
| AM | 08/12 | Imaculada Conceição: `dr-partc` lista como estadual; o ato da Câmara de Manaus é municipal (fora por DEC-58) | - | unconfirmed | Base de atos da Câmara Municipal de Manaus; `dr-partc` C3 |
| AP | 19/03 | São José | Lei sem número no texto que lemos | read | Portal de leis do AP |
| AP | 20/11 | Consciência Negra (também nacional) | Lei sem número no texto que lemos | read | Portal de leis do AP |
| AP | 15/05 | Cabralzinho | Lei 2.213/2017 | read | Portal de leis do AP (não consta em `dr-partc`) |
| AP | 05/10 | Criação do Estado (data magna) | não lido | unconfirmed | `dr-partc` C3 |
| AP | 25/07 | NÃO é feriado: São Tiago | STF ADI 4820 anulou a Lei 1.696/2012; Lei 2.430/2019 deixa a data como comemorativa | cited (ADI); read (Lei 2.430) | Portal de leis do AP; `dr-partc` C3 |
| BA | 02/07 | Independência da Bahia | `dr-partc` cita Constituição art. 6 §3. O texto da Constituição da Bahia que lemos não traz lei de feriado | unconfirmed | `dr-partc` C3; Constituição estadual da Bahia (texto lido) |
| BA | 23 e 24/06 | Pontos facultativos: não são feriado | `dr-partc` C3 | cited | - |
| CE | 25/03 | Abolição da Escravidão (data magna) | EC 73/2011, art. 18 (o texto lido não diz feriado) | unconfirmed | Constituição estadual do CE (texto lido) |
| CE | 19/03 | São José | `dr-partc` diz feriado (Constituição art. 18, par. único) | unconfirmed | `dr-partc` C3 |
| CE | 15/08 | Ponto facultativo estadual: não é feriado | `dr-partc` C3 | cited | - |
| DF | 21/04 | Fundação de Brasília | Lei Distrital 72/1989 (texto lido; a data não aparece no trecho) | cited | `dr-partc` C3; base legal do DF (texto lido) |
| DF | 30/11 | Dia do Evangélico | Lei Distrital 963/1995 | read | Base legal do DF (lida) |
| DF | Corpus Christi | Fontes divergem | - | unconfirmed | `dr-partc` C3 |
| GO | - | Nenhum feriado civil estadual. Lei 20.756/2020 lista 19/03, 26/07 e 24/10 só como pontos facultativos | Lei 20.756/2020 (não lida: a página estadual é só script) | cited | `dr-partc` C3 |
| GO | 20/07/2026 | Data do município de Goiás (movida uma vez por Lei 10.935/2026) | Lei 10.935/2026 | read | Base legislativa de GO. Municipal: fora (DEC-58), não é linha |
| MA | 28/07 | Adesão do Maranhão à Independência | Lei 2.457/1964 (PDF, texto parcial) | read (parcial) | PDF de leis do MA (texto parcial) |
| MA | 08/03 | Lei 12.800/2026 (PDF, texto parcial). Não consta em `dr-partc` | Lei 12.800/2026 | read (parcial) | PDF de leis do MA (texto parcial) |
| MA | Corpus Christi | Lei 11.539/2021 (PDF, texto parcial). `dr-partc` diz "validada pelo STF" (não conferido) | Lei 11.539/2021 | read (parcial) | PDF de leis do MA (texto parcial) |
| MA | 08/12 | Só em blog (municipal) | - | unconfirmed (fora, DEC-58) | `dr-partc` C3 |
| MG | 21/04 | Data Magna (coincide com Tiradentes e com o nacional) | Lei não encontrada | unconfirmed | `dr-partc` C3 |
| MT | - | Nenhum feriado confirmado. Lei 7.879/2002 (20/11) não foi lida (timeout). Um blog diz que MT não tem feriado estadual | Lei 7.879/2002 | unconfirmed | Portal legislativo de MT (timeout) |
| MS | - | Em espera (DEC-57). Lead: 11/10, feriado declarado (lido; número da lei não lido) | - | em espera | Base legislativa de MS (lida) |
| PA | 15/08 | Adesão do Grão-Pará à Independência | Lei 5.999/1996 chama "data magna" (texto lido não diz feriado) | unconfirmed | PDF de leis do PA (texto parcial); `dr-partc` C3 |
| PB | 05/08 | Fundação da Paraíba (data magna e feriado civil) | Norma SAPL 11988 | read | Base legislativa de PB (SAPL) |
| PE | 06/03 | Revolução Pernambucana | Lei 13.386/2007 (data magna com ponto facultativo) e Lei 16.241/2017 (calendário de datas comemorativas). `dr-partc` diz feriado | unconfirmed (conflito) | Portal legislativo de PE (textos lidos); `dr-partc` C3 |
| PE | 24/06 | São João: feriado municipal em várias cidades, não estadual | - | fora (DEC-58) | `dr-partc` C3 |
| PI | 19/10 | Dia do Piauí (data magna) | Norma SAPL 5849 | read | Base legislativa de PI (SAPL) |
| PR | - | Nenhum feriado civil estadual. 19/12 NÃO é feriado | Lei 18.384/2014 (revoga a Lei 4.658/1962) | read | Portal legislativo do PR (lido) |
| RJ | 23/04 | São Jorge | Lei 5.198/2008 | read | Base legislativa do RJ (ALERJ) |
| RJ | Terça de Carnaval (Páscoa - 47) | Carnaval | Lei 5.243/2008 | read | Base legislativa do RJ (ALERJ) |
| RJ | 20/11 | Consciência Negra (também nacional) | Lei 4.007/2002 | read | Base legislativa do RJ (ALERJ) |
| RJ | Corpus Christi (Páscoa + 60) | Corpus Christi | Lei 11.002/2025. STF ADI 7898: constitucional (julgada em 22/06/2026, DJe 02/07/2026) | lei lida (TLS não verificado); STF ADI 7898 (cited) | Base legislativa do RJ (ALERJ); `dr-partc` C3 |
| SC | 11/08 | Criação da Capitania de SC (data magna) | Lei 12.906/2004 | read | Portal legislativo de SC (lido) |
| SC | 25/11 | Santa Catarina de Alexandria. Dia útil: passa ao domingo seguinte (R13) | Lei 10.306/1996; Lei 13.408/2005; texto consolidado Lei 18.531/2022 | read (texto); regra de transferência cited | Portal legislativo de SC (textos lidos); `dr-partc` C3 |
| SP | 09/07 | Revolução Constitucionalista de 1932 | Lei 9.497/1997 (texto consolidado até a Lei 17.264/2020) | read | Portal legislativo de SP (lido) |
| SP | 20/11 | Dia Estadual da Consciência Negra (também nacional) | Lei 17.746/2023 | read | Portal legislativo de SP (lido) |
| RN | - | Em espera (DEC-57). Lead: 03/10, Lei 8.913/2006 (lida) | - | em espera | PDF legislativo do RN (lido) |
| RS | - | Em espera (DEC-57). Lead: 20/09, data magna (Constituição estadual, texto lido; ato legal não claro) | - | em espera | Constituição estadual do RS (texto lido) |
| RO | 04/01 | Criação do Estado (data magna e feriado civil) | Norma SAPL 4958 | read | Base legislativa de RO (SAPL) |
| RO | 18/06 | NÃO é feriado (Dia do Evangélico) | STF ADI 3940 (março de 2020) | cited | Base legislativa de RO (SAPL); `dr-partc` C3 |
| RR | - | Em espera (DEC-57). Lead: 05/10 (texto não recuperado) | - | em espera | Constituição estadual de RR (PDF) |
| SE | - | Em espera (DEC-57). Lead: 08/07 (`dr-partc`, sem lei lida) | - | em espera | `dr-partc` C3; Constituição estadual de SE (texto lido) |
| ES | - | Em espera (DEC-57). Lead: Nossa Senhora da Penha, Lei 11.010/2019 (texto lido; data no texto) | Lei 11.010/2019 | em espera | Portal legislativo do ES (texto lido) |
| TO | - | Em espera (DEC-57). Leads: 18/03 (Lei 960/1998), 05/10 (Lei 098/1989), 08/09 (Lei 627/1993) | Leis listadas | em espera | PDFs de leis do TO (lidos) |

As 27 UFs estão na tabela. Para as UFs em espera, a tabela só registra leads até a espera ser suspensa.

## Casos de borda

- `isHoliday(2026-02-30)`: `invalid_argument` (R2). Ponto em aberto 4.
- `isHoliday(2026-12-25)` sem `uf`: `true` (R3).
- `isHoliday(2026-12-25, "SP")`: `true` (R3, R6).
- `isHoliday(2026-04-03)` sem `uf`: `true`. Sexta-feira Santa, `consensus` (R4).
- `isHoliday(2026-02-17)` sem `uf`: `false`. Carnaval é ponto facultativo federal (R5).
- `isHoliday(2026-02-17, "RJ")`: `true`. Terça de Carnaval é lei estadual RJ (R6, linha Lei 5.243/2008).
- `isHoliday(2026-06-04)` sem `uf`: `false` (R5). Com `"RJ"`: `true` (R12, linha RJ).
- `isHoliday(2026-10-30)` sem `uf`: `false`. Ponto facultativo federal de 2026 (R5).
- `isHoliday(2026-07-25, "AP")`: `false`. São Tiago não é feriado (AP).
- `isHoliday(2026-06-18, "RO")`: `false`. Dia do Evangélico não é feriado em RO (ADI 3940, cited).
- `isHoliday(2026-12-19, "PR")`: `false`. Lei 18.384/2014 (lida).
- `isHoliday(2026-11-25, "SC")`: `false`. 25/11/2026 é quarta-feira e passa para o domingo seguinte (R13).
- `isHoliday(2026-11-29, "SC")`: resposta depende do ponto em aberto 9.
- `isHoliday(2026-12-08, "AM")`: `unsupported` (linha em conflito do R9: `dr-partc` diz estadual, o texto que lemos é municipal). Não é `false`. Municipal fica fora (R10).
- `isHoliday(2026-07-02, "BA")`: `true`, linha `consensus` apoiada em `dr-partc` (R9, DEC-57).
- `isHoliday(2026-03-19, "CE")`: `true`, linha `consensus` apoiada em `dr-partc` (R9, DEC-57).
- `isHoliday(2026-03-06, "PE")`: `unsupported` (linha em conflito do R9: as leis que lemos dizem data magna e ponto facultativo; `dr-partc` diz feriado).
- `isHoliday(2026-07-08, "SE")`: `unsupported` (R7, UF em espera).
- `isHoliday(2026-12-25, "ES")`: `unsupported` (R7). Espera vale para qualquer data com UF.
- `isHoliday(2026-12-25, "sp")`: vale como SP (C-NORM-9). `isHoliday(2026-12-25, "XX")`: `invalid_argument` (UF desconhecida).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `2026-01-01` (sem UF) | isHoliday | true | R3 | secondary | `dr-partc` C2 (Lei 662/1949 art. 1 em C1) |
| `2026-04-05` (Páscoa de 2026) | computus | 2026-04-05 | R11 | derived | Algoritmo; confere com `dr-partc` C2 (03/04 e 04/06) |
| `2026-04-03` (sem UF) | isHoliday | true | R4 | secondary | `dr-partc` C2 (Sexta-feira Santa, 03/04/2026) |
| `2026-02-17` (sem UF) | isHoliday | false | R5 | secondary | `dr-partc` C2 (ponto facultativo) |
| `2026-02-17` (RJ) | isHoliday | true | R6, R12 | official | Lei 5.243/2008 (RJ, texto lido) |
| `2026-06-04` (sem UF) | isHoliday | false | R5 | secondary | `dr-partc` C2 (Corpus Christi, ponto facultativo) |
| `2026-06-04` (RJ) | isHoliday | true | R12 | secondary | ADI 7898 (cited); Base legislativa do RJ (ALERJ) (lei lida, TLS não verificado) |
| `2026-10-30` (sem UF) | isHoliday | false | R5 | secondary | `dr-partc` C2 (ponto facultativo, Portaria MGI 8.821/2026) |
| `2026-07-25` (AP) | isHoliday | false | Tabela AP | secondary | ADI 4820 (cited); Lei 2.430/2019 (lida) |
| `2026-06-18` (RO) | isHoliday | false | Tabela RO | secondary | ADI 3940 (cited) |
| `2026-12-19` (PR) | isHoliday | false | Tabela PR | official | Lei 18.384/2014 (lida) |
| `2026-11-25` (SC) | isHoliday | false | R13 | derived | Quarta-feira. Passa para 29/11 (domingo) |
| `2026-12-25` (SP) | isHoliday | true | R3, R6 | secondary | `dr-partc` C2 |
| `2026-12-25` (ES) | isHoliday | unsupported | R7 | convention | DEC-57 (ES em espera) |
| `2026-02-30` | isHoliday | invalid_argument | R2 | convention | Ponto em aberto 4 |
| `2026-12-25` (XX) | isHoliday | invalid_argument | C-NORM-9 | convention | UF desconhecida |

Casos `secondary` vêm da compilação secundária (`dr-partc` ou leis citadas por ela). Casos `official` vêm de texto de lei Tier 1 que lemos. Casos `derived` são calculados a partir das regras (R11, R13). Nenhum caso depende de texto parcial como única fonte.

## Pontos em aberto

1. **Sexta-feira Santa.** O DEC-57 trata como data do calendário federal, por prática do art. 2 da Lei 9.093/1995. `dr-partc` C1 diz que o art. 2 trata de feriados religiosos municipais, incluída a Sexta-feira da Paixão. A prática federal (Portarias do MGI, CPC) é o único apoio. R4 fica `consensus`. Isso conflita com o DEC-57. Em aberto: a Sexta-feira Santa é feriado nacional, e com base em qual fonte?
2. **Vigência.** Nenhuma fonte que temos diz a partir de qual ano vale a Lei 14.759/2023 (20/11). Só a linha de MT, fonte Tier 2, diz "desde 2024". Também não há data de vigência para a Lei 11.002/2025 (RJ, Corpus Christi). Não há faixa de anos definida em nenhuma fonte: o único calendário anual é o de 2026 (Portaria MGI 11.460/2025). Em aberto: qual faixa de anos a biblioteca cobre? Precisa do texto das leis.
3. **Tipo da data por linguagem.** Nenhuma regra de `conventions.md` define o tipo da data. Proposta: o tipo de data nativo de cada linguagem na API, e `AAAA-MM-DD` como texto na CLI e no MCP. Em aberto: confirmar.
4. **Data inválida.** C-ERR-1 põe `date` em `invalid_argument`. O tipo `predicate` manda devolver `false` para valor ruim. Proposta: data inexistente é `invalid_argument` (R2). Em aberto: qual regra vale? A resposta muda a regra de predicado ou C-ERR-1.
5. **O escopo UF inclui o nacional?** R6 diz que sim. Nenhuma fonte diz isso. Vem da leitura do catálogo: "state scope raises unsupported; national scope works". Em aberto: confirmar.
6. **`uf` opcional.** C-SIG-9 pede UF como argumento explícito. Aqui `uf` é opcional, e sem ele vale só o nacional. Alternativa: `uf` obrigatório, com um código de nacional. Em aberto: qual forma? Também em aberto: `getHolidays` aparece como `list` no catálogo e `lookup` em C-SIG (tabela de tipos). Conflito de tipo entre catálogo e convenção.
7. **`date.convertToWords` no catálogo.** Está no domínio `date`, com as fontes de feriado e a nota "DEC-60: our own words spec". Parece entrada errada. Palavras de moeda estão em `currency` e de números em `number`. Não foi alterado. Em aberto: corrigir a entrada do catálogo.
8. **Algoritmo da Páscoa (R11).** Nenhuma fonte lida define a Páscoa. O algoritmo é uma escolha nossa. Confere com as datas de 2026 de `dr-partc` e com os anos conhecidos em uma checagem de sanidade. Em aberto: há uma fonte citável ou vetores de teste de um documento oficial?
9. **SC 29/11.** A compilação secundária diz que 25/11 "transfere para o domingo". Não diz se o domingo aparece como feriado em `isHoliday`, ou se a transferência só afeta dia útil. Em aberto: qual dos dois?
10. **UF sem linha confirmada (R9).** BA, CE, MG, MT, PA e PE não têm linha confirmada por texto que lemos, e AC, AL, AM, AP e DF têm datas não confirmadas. Seguindo o DEC-57, linhas apoiadas na compilação secundária saem como `consensus`; só as três linhas em conflito levantam `unsupported` (DEC-48).
11. **PE 06/03.** `dr-partc` diz feriado (Lei 16.241/2017). O texto lido da Lei 16.241/2017 é calendário de datas comemorativas, e a Lei 13.386/2007 diz data magna com ponto facultativo. Pelo que lemos, não é feriado. Fica como conflito (R9). Em aberto: 06/03 é feriado estadual de PE?
12. **Proveniência do `isHoliday`.** Corrigida no catálogo (DEC-49). C-PROV-1 dá a pior proveniência entre as regras. Com as linhas estaduais e a Sexta-feira Santa em `consensus`, a função é `consensus`.
13. **Lei 662/1949: status.** Uma nota anterior diz que o texto foi lido, e o catálogo diz `cited`. A busca no Planalto deu timeout, então a fonte fica `cited`. Em aberto: o texto foi lido depois? Se sim, o status passa a `read`.
14. **Leis estaduais sem id.** Leis estaduais não têm id em `sources.json`. Em aberto: dar a cada uma um id no catálogo, para que uma linha possa passar a `read` com localização de artigo.
15. **MA 08/03 e AC 20/01.** MA 08/03 (Lei 12.800/2026) vem de PDF parcial e não consta em `dr-partc`. AC 20/01 tem redação incerta e `dr-partc` diverge. Ficam fora até ler o texto completo.
16. **Feriados em espera.** ES, MS, RN, RS, RR, SE e TO têm leads na tabela. Nenhum entra no motor enquanto o DEC-57 estiver em vigor.
