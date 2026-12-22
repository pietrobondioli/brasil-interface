# Unidades da Federação (`state`)

> Catálogo (gerado, não editar): família `territory` · `state.getByIbgeCode` (official, read, ainda sem contrato), `state.getCapital` (consensus, unconfirmed, ainda sem contrato), `state.getCodeByName` (official, read, ainda sem contrato), `state.getNameByCode` (official, read, ainda sem contrato), `state.getRegions` (official, read, ainda sem contrato), `state.getTimezone` (official, read, ainda sem contrato), `state.list` (official, read, ainda sem contrato), `state.listByRegion` (official, read, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

As unidades da Federação (UF) são os 26 estados e o Distrito Federal. Cada UF tem um código IBGE de 2 dígitos, uma sigla de 2 letras, um nome, uma região e uma capital. O IBGE publica os códigos, as siglas, os nomes e as regiões. O fuso horário de cada UF vem de lei federal: o Decreto 2.784/1913, com as alterações da Lei 12.876/2013. Esta função é de tabela fixa: não consulta a internet.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `ibge-localidades-api` | IBGE, API de localidades, endpoint `/estados` (JSON arquivado) | 1 | Campos `id`, `sigla`, `nome` e `regiao` (com `id`, `sigla`, `nome`) de cada UF | read | Lista de 27 linhas. Não traz capital nem fuso |
| `lei-12876-2013` | Lei 12.876, de 30 de outubro de 2013 | 1 | Art. 1º, que altera o art. 2º do Decreto 2.784/1913: alíneas b, c e e | read | Dá os fusos vigentes. Em vigor desde a data que a própria lei fixa |
| `decreto-2784-1913` | Decreto 2.784, de 18 de junho de 1913 (texto arquivado, com as redações de 2008 e 2013) | 1 | Art. 2º, alíneas a (Fernando de Noronha e Trindade) e d (revogada) | read | Histórico e base da estrutura de quatro fusos. Não decide nenhum valor vigente além do que a Lei 12.876/2013 diz |
| `lei-11662-2008` | Lei 11.662, de 24 de abril de 2008 | 1 | Art. 1º, alterações de fuso do Acre e de parte do Amazonas | read | Revogada pela Lei 12.876/2013 (art. 2º). Só histórico. Não decide nenhum valor |
| `ibge-dtb-2025` | IBGE, Divisão Territorial Brasileira 2025 (relatório de municípios, arquivado) | 1 | Linhas dos 27 municípios capitais: código de 7 dígitos e nome | read | Confirma os nomes e códigos das capitais. Não traz a marca de capital |

O que as fontes **não** resolvem: (a) quais municípios são capitais. O relatório do IBGE não marca capital, e nenhuma lei lida define isso. (b) A linha que divide o Amazonas entre os fusos -04:00 e -05:00: a lei define a linha por municípios, e não há tabela de municípios desse trecho no arquivo. (c) Horário de verão: nenhuma fonte lida trata dele.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `state.getByIbgeCode` | lookup | `(code: string) -> optional<Record>` | nenhuma | nenhum (retorna none) |
| `state.getNameByCode` | lookup | `(code: string) -> optional<string>` | nenhuma | nenhum (retorna none) |
| `state.getCodeByName` | lookup | `(name: string) -> optional<string>` | nenhuma | nenhum (retorna none) |
| `state.getCapital` | lookup | `(uf: string) -> string` | nenhuma | `invalid_argument` (campo `uf`) |
| `state.getTimezone` | lookup | `(uf: string) -> string` | nenhuma | `invalid_argument` (campo `uf`), `unsupported` (AM, DEC-118) |
| `state.list` | list | `() -> list<Record>` | nenhuma | nenhum |
| `state.listByRegion` | list | `(region: string) -> list<Record>` | nenhuma | `invalid_argument` (campo `region`) |
| `state.getRegions` | list | `() -> list<Record>` | nenhuma | nenhum |

Registros (mesmo nome dos campos em todas as linguagens, depois da geração do contrato):

- `State`: `{ibgeCode, uf, name, region}`. `ibgeCode` é texto de 2 dígitos. `uf` é a sigla. `region` é a sigla da região (`N`, `NE`, `SE`, `S`, `CO`).
- `Region`: `{code, name}`. Exemplo: `{code: "N", name: "Norte"}`.

## Normalização

- Códigos (`getByIbgeCode`, `getNameByCode`): texto. Valem C-NORM-1 e C-NORM-2. Um código é 2 dígitos ASCII (`11` a `53`). Qualquer outro valor não tem linha na tabela (R4).
- UF (`getCapital`, `getTimezone`): C-NORM-9. Duas letras ASCII, sem diferença de caixa, com trim. Sigla fora das 27 é `invalid_argument`.
- Região (`listByRegion`): trim e letras ASCII viram maiúsculas (C-NORM-5). Valor fora de `N`, `NE`, `SE`, `S` e `CO` é `invalid_argument`.
- Nome (`getCodeByName`): trim (C-NORM-2), dobra de acentos e de caixa (C-NORM-10), e sequência de espaços ASCII vira um espaço, como em DEC-45 para municípios. Igualdade exata com um dos 27 nomes depois da dobra.
- Forma canônica do código: 2 dígitos, como `35`. Forma canônica da UF: sigla maiúscula, como `SP`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `state.R1` | As 27 UFs (26 estados e o DF) têm código IBGE, sigla e nome como na tabela de UFs abaixo | list, getByIbgeCode, getNameByCode, getCodeByName, listByRegion | `ibge-localidades-api` (campos `id` e `sigla`) | official | read |
| `state.R2` | O nome de cada UF é o campo `nome` da API do IBGE, com acentos e caixa de título | getNameByCode, getCodeByName, list, listByRegion | `ibge-localidades-api` (campo `nome`) | official | read |
| `state.R3` | Há cinco regiões: `N` (Norte), `NE` (Nordeste), `SE` (Sudeste), `S` (Sul) e `CO` (Centro-Oeste). Cada UF pertence a uma região | getRegions, listByRegion, list, getByIbgeCode | `ibge-localidades-api` (campo `regiao`) | official | read |
| `state.R4` | Código que não é 2 dígitos, ou que não tem linha na tabela (por exemplo `3`, `SP`, `99`), devolve none. Nunca levanta erro pela chave (C-NULL-1) | getByIbgeCode, getNameByCode | C-NULL-1 | convention | n/a |
| `state.R5` | Sigla que não é uma das 27 (depois de trim e caixa, C-NORM-9) levanta `invalid_argument` com `field` = `uf` | getCapital, getTimezone | C-NORM-9; C-ERR-1 | convention | n/a |
| `state.R6` | Região que não é `N`, `NE`, `SE`, `S` ou `CO` (depois de trim e caixa) levanta `invalid_argument` com `field` = `region` | listByRegion | C-NORM-5; C-ERR-1 | convention | n/a |
| `state.R7` | Busca por nome: igualdade exata depois de trim, dobra de acentos e caixa, e com espaços repetidos reduzidos a um. Sem busca parcial. Sem resultado devolve none | getCodeByName | C-NORM-10; DEC-45 | convention | n/a |
| `state.R8` | Fuso `-03:00`: DF, RS, SC, PR, SP, RJ, MG, ES, GO, TO, BA, SE, AL, PE, PB, RN, CE, PI, MA, PA e AP | getTimezone | `lei-12876-2013` (art. 1º, alínea b) | official | read |
| `state.R9` | Fuso `-04:00`: MT, MS, RO e RR. A parte do AM a leste da linha de R11 também é `-04:00` | getTimezone | `lei-12876-2013` (art. 1º, alínea c) | official | read |
| `state.R10` | Fuso `-05:00`: AC. A parte do AM a oeste da linha de R11 também é `-05:00` | getTimezone | `lei-12876-2013` (art. 1º, alínea e, itens 1 e 2) | official | read |
| `state.R11` | O AM tem dois fusos, divididos pela linha que parte de Tabatinga e vai a Porto Acre. Como não há tabela de municípios desse trecho, `getTimezone("AM")` levanta `unsupported` (DEC-118) | getTimezone | `lei-12876-2013` (art. 1º, alíneas c e e); DEC-118 | official | read |
| `state.R12` | `getTimezone` devolve o deslocamento de Greenwich como texto `-HH:MM`: `-03:00`, `-04:00` ou `-05:00`. Não é nome de fuso IANA | getTimezone | C-SIG-2; DEC-118 | convention | n/a |
| `state.R13` | Cada UF tem a capital da tabela de capitais abaixo. Os nomes e códigos dos municípios estão confirmados no DTB 2025. A marca de capital não está em nenhuma fonte lida | getCapital | `ibge-dtb-2025` (nomes e códigos conferidos); marca de capital: leitura nossa | consensus | unconfirmed |

Tabela de UFs (R1, R2, R3, R8 a R11). O fuso é o deslocamento de Greenwich:

| Código | UF | Nome | Região | Fuso |
|---|---|---|---|---|
| 11 | RO | Rondônia | N | -04:00 |
| 12 | AC | Acre | N | -05:00 |
| 13 | AM | Amazonas | N | -04:00 e -05:00 (R11) |
| 14 | RR | Roraima | N | -04:00 |
| 15 | PA | Pará | N | -03:00 |
| 16 | AP | Amapá | N | -03:00 |
| 17 | TO | Tocantins | N | -03:00 |
| 21 | MA | Maranhão | NE | -03:00 |
| 22 | PI | Piauí | NE | -03:00 |
| 23 | CE | Ceará | NE | -03:00 |
| 24 | RN | Rio Grande do Norte | NE | -03:00 |
| 25 | PB | Paraíba | NE | -03:00 |
| 26 | PE | Pernambuco | NE | -03:00 |
| 27 | AL | Alagoas | NE | -03:00 |
| 28 | SE | Sergipe | NE | -03:00 |
| 29 | BA | Bahia | NE | -03:00 |
| 31 | MG | Minas Gerais | SE | -03:00 |
| 32 | ES | Espírito Santo | SE | -03:00 |
| 33 | RJ | Rio de Janeiro | SE | -03:00 |
| 35 | SP | São Paulo | SE | -03:00 |
| 41 | PR | Paraná | S | -03:00 |
| 42 | SC | Santa Catarina | S | -03:00 |
| 43 | RS | Rio Grande do Sul | S | -03:00 |
| 50 | MS | Mato Grosso do Sul | CO | -04:00 |
| 51 | MT | Mato Grosso | CO | -04:00 |
| 52 | GO | Goiás | CO | -03:00 |
| 53 | DF | Distrito Federal | CO | -03:00 |

Tabela de capitais (R13). O código é o do município no DTB 2025, com 7 dígitos, que começa pelo código da UF:

| UF | Capital | Código do município |
|---|---|---|
| RO | Porto Velho | 1100205 |
| AC | Rio Branco | 1200401 |
| AM | Manaus | 1302603 |
| RR | Boa Vista | 1400100 |
| PA | Belém | 1501402 |
| AP | Macapá | 1600303 |
| TO | Palmas | 1721000 |
| MA | São Luís | 2111300 |
| PI | Teresina | 2211001 |
| CE | Fortaleza | 2304400 |
| RN | Natal | 2408102 |
| PB | João Pessoa | 2507507 |
| PE | Recife | 2611606 |
| AL | Maceió | 2704302 |
| SE | Aracaju | 2800308 |
| BA | Salvador | 2927408 |
| MG | Belo Horizonte | 3106200 |
| ES | Vitória | 3205309 |
| RJ | Rio de Janeiro | 3304557 |
| SP | São Paulo | 3550308 |
| PR | Curitiba | 4106902 |
| SC | Florianópolis | 4205407 |
| RS | Porto Alegre | 4314902 |
| MS | Campo Grande | 5002704 |
| MT | Cuiabá | 5103403 |
| GO | Goiânia | 5208707 |
| DF | Brasília | 5300108 |

## Casos de borda

- `"3"`, `"003"` e `"SP"` em `getByIbgeCode`: none (R4). `"SP"` é sigla, não código.
- `"sp"` em `getTimezone`: `"-03:00"`. A caixa não importa para UF (C-NORM-9).
- `"SE"` em `listByRegion` é a região Sudeste (MG, ES, RJ, SP). `"SE"` em `getTimezone` é o estado de Sergipe (`-03:00`). A mesma sigla tem dois sentidos, por isso os parâmetros têm nomes diferentes.
- `"AM"` em `getTimezone`: `unsupported` (R11, DEC-118). Em `list` e `getCodeByName`, o AM aparece normalmente, porque esses dados não dependem do fuso.
- `""` em `getCodeByName`: none (R7). Nome vazio não é erro.
- `"  São   Paulo "` em `getCodeByName`: `"35"` (trim e espaços repetidos, R7).
- `"Fernando de Noronha"` em `getCodeByName`: none. O arquipélago não é UF, e o art. 2º, alínea a, do decreto não entra na tabela (ver Pontos em aberto).
- `"XX"` em `getCapital`: `invalid_argument` (R5).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `35` | getByIbgeCode | `{ibgeCode: "35", uf: "SP", name: "São Paulo", region: "SE"}` | R1, R2, R3 | official | `ibge-localidades-api` |
| `99` | getByIbgeCode | none | R4 | convention | C-NULL-1 |
| `SP` | getByIbgeCode | none | R4 | convention | C-NULL-1 |
| `35` | getNameByCode | `"São Paulo"` | R2 | official | `ibge-localidades-api` |
| `Pará` | getCodeByName | `"15"` | R2, R7 | derived | nome exato |
| `sao  paulo` | getCodeByName | `"35"` | R7 | derived | dobra de acento e caixa, espaços |
| `Par` | getCodeByName | none | R7 | derived | sem busca parcial |
| `AC` | getTimezone | `"-05:00"` | R10, R12 | official | `lei-12876-2013`, art. 1º, alínea e |
| `DF` | getTimezone | `"-03:00"` | R8 | official | `lei-12876-2013`, art. 1º, alínea b |
| `MS` | getTimezone | `"-04:00"` | R9 | official | `lei-12876-2013`, art. 1º, alínea c |
| `AM` | getTimezone | `unsupported` | R11 | convention | DEC-118 |
| `XX` | getTimezone | `invalid_argument` (uf) | R5 | convention | C-NORM-9 |
| `BA` | getCapital | `"Salvador"` | R13 | derived | tabela de capitais, código 2927408 |
| `CO` | listByRegion | MS, MT, GO, DF (nessa ordem) | R6, R1 | derived | ordem por código (C-NULL-2) |
| `SE` | listByRegion | MG, ES, RJ, SP (nessa ordem) | R3 | official | `ibge-localidades-api` (`regiao`) |
| (sem entrada) | getRegions | CO, N, NE, S, SE, nessa ordem | R3 | official | `ibge-localidades-api` (`regiao`) |

## Pontos em aberto

1. **Capital** (R13). Nenhuma fonte lida diz que um município é capital. Os nomes e códigos estão confirmados no DTB 2025. Próximo passo: achar um texto federal ou do IBGE que diga quais municípios são capitais.
2. **Amazonas** (R11, DEC-118). Para devolver o fuso certo do AM, falta a tabela de municípios a oeste da linha de Tabatinga e Porto Acre. Até lá, a função é `unsupported`.
3. **Fernando de Noronha** (art. 2º, alínea a, do decreto, fuso `-02:00`). O arquipélago é de Pernambuco, mas não entra na tabela de UFs. Esta função não o modela.
4. **Horário de verão.** Nenhuma fonte lida trata dele, e a função não o modela. Pela nossa leitura (não lida), o horário de verão não está em vigor. Próximo passo: ler a regra federal vigente.
5. **Lei 11.662/2008.** Revogada pela Lei 12.876/2013. Fica no contrato só como histórico. Nenhuma saída depende dela.
