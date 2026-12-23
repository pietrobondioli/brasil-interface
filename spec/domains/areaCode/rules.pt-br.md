# Código de área, DDD (`areaCode`)

> Catálogo (gerado, não editar): família `territory` · `areaCode.getByMunicipalityCode` (official, read, ainda sem contrato), `areaCode.getInfo` (official, read, ainda sem contrato), `areaCode.listByState` (official, read, ainda sem contrato)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O DDD é o código de área de dois dígitos que começa um número de telefone brasileiro (ver `phone`). A Anatel o atribui a municípios. A tabela atual tem 67 códigos, e cada município atual tem exatamente um. O DDD não coincide com o estado: quatro códigos cobrem dois estados cada (42, 47 e 49 cobrem PR e SC; 61 cobre DF e GO). Os dados vêm de um arquivo da Anatel, `pgcn.zip` (tabela `Codigos_Nacionais.csv`), que dá o DDD (`CN`) de cada município (`CO_MUNICIPIO`, o código IBGE de 7 dígitos) e uma marca de vigência (`VIGENTE`).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `anatel-pgcn` | Anatel `pgcn.zip`, arquivo `Codigos_Nacionais.csv` (município para CN), buscado em 2026-12-20 | 1 | colunas `CO_MUNICIPIO`, `SG_UF`, `CN`, `VIGENTE` | read | Arquivado em `spec/evidence/anatel-pgcn.zip`. Lido por inteiro em 2026-12-20: 5.585 linhas, sendo 5.571 com `VIGENTE` = `Sim`. O arquivo não tem data própria. O conjunto de `CO_MUNICIPIO` é igual ao do DTB 2025 do IBGE (ver `ibge-dtb-2025`). |
| `ibge-dtb-2025` | IBGE, Divisão Territorial Brasileira 2025 | 1 | códigos de município | read | Os 5.571 códigos de município vigentes do `pgcn` são iguais ao conjunto do DTB 2025, conferido em 2026-12-22. |
| `anatel-res-749-2022` | Resolução Anatel 749/2022 (Regulamento de Numeração) | 1 | arts. 11-12 | read | Não tem lista de DDD. Dá os tamanhos de número que `phone` usa. Não dá a tabela de município para DDD. |
| `dr-a11` | Compilação de pesquisa secundária (dez. 2026), seção A11 (telefones e 67 DDDs) | 2 | seção A11 | read | A tabela de 67 códigos é igual à coluna `CN` do `pgcn`, conferido em 2026-12-22. As notas sobre 42, 47, 49 e 61 também batem com o arquivo. |

O que as fontes **não** resolvem: a data da tabela (o arquivo não tem, ver R8), e a regra que separa um DDD de um prefixo de tronco (fora de escopo, `phone` ponto em aberto 4).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `areaCode.getByMunicipalityCode` | lookup | `(code: string) -> optional<string>` | nenhuma | nenhum: a chave nunca levanta erro (C-NULL-1) |
| `areaCode.getInfo` | inspect | `(ddd: string) -> record<AreaCodeInfo>` | nenhuma | `invalid_input` (não é um dos 67 códigos) |
| `areaCode.listByState` | list | `(uf: string) -> list<string>` | nenhuma | `invalid_argument` (UF falha o C-NORM-9 ou não é uma das 27) |

Registro `AreaCodeInfo`: `ddd` (texto, 2 dígitos), `states` (lista de siglas de UF, ordenada, sem repetição; um ou dois itens).

## Normalização

- `ddd`: C-NORM-2 (trim) e C-NORM-3 (espaços em qualquer posição), depois exatamente 2 dígitos ASCII (C-NORM-4). Sem outros separadores. Só valem os 67 códigos da R2. Vale o C-NORM-7: sem preenchimento, então `"9"` não é `"09"`.
- `code` (município): C-NORM-2 (trim) e C-NORM-3 (espaços em qualquer posição), depois exatamente 7 dígitos ASCII (C-NORM-4). Hífen e outros separadores não são removidos (R3).
- `uf`: C-NORM-9 (duas letras, sem diferença de caixa, com trim).

## Regras

| Id da regra | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `areaCode.R1` | A tabela de DDD tem 67 códigos: os valores de `CN` das linhas vigentes (`VIGENTE` = `Sim`) do `pgcn`. São 11-19, 21, 22, 24, 27, 28, 31-35, 37, 38, 41-49, 51, 53-55, 61-69, 71, 73-75, 77, 79, 81-89, 91-99 | todas as funções | `anatel-pgcn` (`CN`, linhas vigentes); `dr-a11` (os mesmos 67 códigos) | official | read |
| `areaCode.R2` | Cada município vigente tem exatamente um DDD: o `CN` da sua linha vigente. Nenhum município tem dois. As linhas vigentes cobrem os 5.571 municípios do DTB 2025 | getByMunicipalityCode, listByState, getInfo | `anatel-pgcn` (5.571 linhas vigentes, um `CN` cada); `ibge-dtb-2025` (mesmos códigos) | official | read |
| `areaCode.R3` | `getByMunicipalityCode`: faz trim da chave e tira os espaços (C-NORM-2, C-NORM-3). Se o resultado não tiver exatamente 7 dígitos ASCII, o resultado é `none`. Se o código for um município vigente, o resultado é o seu DDD como texto. Código que não é município vigente é `none`. Linhas com `VIGENTE` = `Não` não são usadas (R7). Nunca levanta erro | getByMunicipalityCode | `anatel-pgcn` (`CO_MUNICIPIO`, `CN`, `VIGENTE`); C-NULL-1 | official | read |
| `areaCode.R4` | `getInfo`: faz trim do DDD e tira os espaços (C-NORM-2, C-NORM-3). Valor que não é um dos 67 códigos da R1 levanta `invalid_input`. Caso contrário, `states` lista o `SG_UF` de cada linha vigente com esse `CN`, ordenado, sem repetição. Resultado: `{ddd, states}` | getInfo | `anatel-pgcn` (`SG_UF`, `CN`); C-SIG-6 (inspect precisa de valor válido) | official | read |
| `areaCode.R5` | `listByState`: a UF precisa passar no C-NORM-9 e ser uma das 27 siglas, senão `invalid_argument`. O resultado são todos os DDDs com pelo menos uma linha vigente nessa UF, como texto, ordenados por número, sem repetição | listByState | `anatel-pgcn` (`SG_UF`, `CN`); C-NORM-9 | official | read |
| `areaCode.R6` | Um DDD pode cobrir duas UFs: 42, 47 e 49 cobrem PR e SC, e 61 cobre DF e GO. Estes são os únicos quatro códigos assim nas linhas vigentes. Então `listByState("PR")` inclui 42, 47 e 49, e `getInfo("61")` tem `states` `["DF", "GO"]` | getInfo, listByState | `anatel-pgcn` (`SG_UF` por `CN`) | official | read |
| `areaCode.R7` | Linhas com `VIGENTE` = `Não` (14 linhas no arquivo) não são usadas por nenhuma função. São municípios ou códigos cuja validade terminou, com data final em `DT_FIM_VIGENCIA` | todas as funções | `anatel-pgcn` (`VIGENTE`) | convention | - |
| `areaCode.R8` | `data.areaCodes` tem `dataVersion` `2026-12-20`, a data em que o arquivo foi buscado, porque o arquivo não tem data própria. Uma nova busca com arquivo diferente é uma nova versão de dados (C-VER-3) | tabela de dados | DEC-139 (a mesma regra do DEC-111 para a lista de bancos); C-VER-3 | convention | - |

## Casos de borda

- `""` e `"   "` como DDD: `getInfo` levanta `invalid_input` (R4). `getByMunicipalityCode` devolve `none` (R3).
- `"9"`, `"091"`, `"1"`: não têm 2 dígitos: `getInfo` levanta `invalid_input` (R4, C-NORM-7).
- `"10"`, `"20"`, `"00"`: dois dígitos, mas não estão nos 67 (R1): `getInfo` levanta `invalid_input`.
- `"11 "` (espaço no fim): aparado, depois válido (R4).
- `"１１"` (dígitos de largura cheia): inválido (C-NORM-4): `getInfo` levanta `invalid_input`.
- `"1100015 "` (código com espaço no fim): aparado, depois procurado (R3).
- `"1100 015"` (espaço no meio): os espaços saem, depois procura `"1100015"` (R3).
- `"110001"` (6 dígitos) e `"11000150"` (8 dígitos): `none` (R3).
- `"1100-015"` (hífen): `none` (R3). O hífen não é removido.
- `"5300108"` (Brasília): `"61"` (R3). `getInfo("61")`: `states` `["DF", "GO"]` (R4, R6).
- `listByState("df")`: `["61"]` (C-NORM-9 sem diferença de caixa).
- `listByState("XX")`: `invalid_argument` (R5).
- As 14 linhas com `VIGENTE` = `Não`: não voltam, mesmo tendo DDD (R7).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `"1100015"` | getByMunicipalityCode | `"69"` | R3 | official | `anatel-pgcn`, linha vigente de Alta Floresta D'Oeste (RO) |
| `"5300108"` | getByMunicipalityCode | `"61"` | R3, R6 | official | `anatel-pgcn`, linha vigente de Brasília (DF) |
| `"3550308"` | getByMunicipalityCode | `"11"` | R3 | official | `anatel-pgcn`, linha vigente de São Paulo (SP) |
| `"110001"` | getByMunicipalityCode | `none` | R3 | derived | 6 dígitos |
| `"42"` | getInfo | `{ddd: "42", states: ["PR", "SC"]}` | R4, R6 | official | `anatel-pgcn` (`CN` 42) |
| `"61"` | getInfo | `{ddd: "61", states: ["DF", "GO"]}` | R4, R6 | official | `anatel-pgcn` (`CN` 61) |
| `"11"` | getInfo | `{ddd: "11", states: ["SP"]}` | R4 | official | `anatel-pgcn` (`CN` 11) |
| `"10"` | getInfo | `invalid_input` | R4 | derived | não está nos 67 (R1) |
| `"DF"` | listByState | `["61"]` | R5 | official | `anatel-pgcn` (`SG_UF` DF) |
| `"PR"` | listByState | `["41", "42", "43", "44", "45", "46", "47", "49"]` | R5, R6 | official | `anatel-pgcn` (`SG_UF` PR) |
| `"SC"` | listByState | `["42", "47", "48", "49"]` | R5, R6 | official | `anatel-pgcn` (`SG_UF` SC) |
| `"XX"` | listByState | `invalid_argument` | R5 | derived | C-NORM-9 |

Contagens (conferidas em 2026-12-22 nas linhas vigentes): o DDD 11 cobre 64 municípios, o 42 cobre 57 (PR 56, SC 1), o 49 cobre 150, o 61 cobre 13 (DF 1, GO 12). Os 67 códigos e os 5.571 municípios fecham a conta.

## Pontos em aberto

1. **Data da tabela (DEC-139).** O arquivo não tem data. A R8 usa a data da busca, 2026-12-20. Em aberto: a Anatel tem uma data para esta tabela? Se tiver, usar como `dataVersion`.
2. **Linhas não vigentes (R7).** As 14 linhas com `VIGENTE` = `Não` não são usadas. Em aberto: confirmar que nenhum produto precisa de códigos que valeram no passado (por exemplo, uma consulta histórica).
3. **Prefixos de tronco e de operadora.** Não estão nesta tabela. Ver `phone` ponto em aberto 4.
4. **Atividade.** Um DDD estar na tabela não diz que o código está em uso ou atribuído hoje. Em aberto: nada além do que já está em `phone` ponto em aberto 13.
