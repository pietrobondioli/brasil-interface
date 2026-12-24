# Município (`municipality`)

> Catálogo (gerado, não editar): família `territory` · `municipality.getByCode` (official, read), `municipality.getCodeByName` (official, read), `municipality.list` (official, read), `municipality.listByAreaCode` (official, read)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A Divisão Territorial Brasileira (DTB) do IBGE lista as UFs, os municípios, os distritos e os subdistritos. Cada município tem um código do IBGE de 7 dígitos. Usamos a planilha de municípios da DTB 2025 (data-base 31/12/2025) como fonte de códigos e nomes: 5.571 municípios, nas 27 UFs. Esta doc cobre `getByCode`, `getCodeByName`, `list` e `listByAreaCode`.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `ibge-dtb-2025` | IBGE, Divisão Territorial Brasileira 2025 | 1 | Arquivo `RELATORIO_DTB_BRASIL_2025_MUNICIPIOS.ods` dentro de `DTB_2025.zip`; planilha `DTB_Municípios`, linhas 8 a 5578 | read | Lida em 20/12/2026: 5.571 linhas, códigos de 7 dígitos sem repetição, 27 UFs. A data-base (31/12/2025) está na linha 4. O arquivo não traz licença. A publicação (30/03/2026) vem só de `dr-partd`. Não traz a fórmula do dígito 7 (Pontos em aberto, item 10). |
| `ibge-localidades-api` | IBGE, API de localidades | 1 | `/estados`: campos `id` e `sigla` | read | Usada só para a sigla de cada UF (R9). A rota `/estados/{UF}/municipios` não é usada. |
| `dr-a16` | Compilação secundária de pesquisa (dez/2026), A16 chaves NF-e/NFS-e | 2 | Seção A16 | read | Diz que o cMun do IBGE tem 7 dígitos. A DTB confirma. Tier 2, só reforço. |
| `dr-partd` | Compilação secundária de pesquisa (dez/2026), Parte D | 2 | Listagem da DTB 2025 | read | Diz a data de publicação (30/03/2026) e que a licença formal não consta nos excertos. Tier 2. |
| `anatel-pgcn` | Anatel, `pgcn.zip` | 1 | `pgcn.zip` (arquivo município para CN) | read | Cabeçalho confirmado. Não é usada por `getByCode` nem por `getCodeByName`. Serve `listByAreaCode` (R11, R12). |

O que as fontes **não** resolvem: a regra de casamento por nome (a decisão é DEC-45, não uma fonte) e os caracteres especiais dos nomes (Pontos em aberto, itens 2 e 3).

Licença: o arquivo da DTB não traz licença embutida. Verificação concluída (ver `NOTICE`): o reuso, a redistribuição e o uso comercial com atribuição (`Fonte: IBGE — Divisão Territorial Brasileira (DTB) 2025 e API de Localidades`) são permitidos pelo Decreto nº 8.777/2016 (Art. 2º III e Art. 3º IV), pela LAI (Lei nº 12.527/2011, Art. 8º §3º II–III) e pela Lei nº 9.610/1998 (Art. 8º IV). Produtos territoriais do IBGE seguem CC BY 4.0 onde declarado.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `municipality.getByCode` | lookup | `(code: string) -> optional<record<MunicipalityInfo>>` | nenhuma | nenhum: a chave nunca gera erro (C-NULL-1) |
| `municipality.getCodeByName` | lookup | `(name: string, uf: string) -> optional<string>` | nenhuma | `invalid_argument` (UF); o nome nunca gera erro (R5) |
| `municipality.list` | list | `() -> list<record<MunicipalityInfo>>` | nenhuma | nenhum (R10) |
| `municipality.listByAreaCode` | list | `(ddd: string) -> list<record<MunicipalityInfo>>` | nenhuma | `invalid_input` (DDD que não é um dos 67 códigos, R11) |

Registro `MunicipalityInfo`: `code` (texto, 7 dígitos), `name` (nome como publicado), `uf` (sigla, 2 letras).

A UF é argumento obrigatório (C-SIG-9). Sem ela, o nome não tem sentido: 240 nomes (sem acento e sem caixa) aparecem em mais de uma UF, como `Pau D'Arco`, que existe no Pará e no Tocantins.

## Normalização

- Código (`getByCode`): `trim` (C-NORM-2); espaços tirados (C-NORM-3, DEC-155); nenhum outro separador; só dígitos ASCII (C-NORM-4); 7 dígitos (R7). Caixa não se aplica.
- Nome (`getCodeByName`): R3.
- UF: C-NORM-9. Duas letras ASCII, sem diferença de caixa, com `trim` antes. Tem de ser uma das 27 siglas de `ibge-localidades-api` (R2).
- Forma canônica do código: os 7 dígitos, sem separador (R1). `getByCode` e `getCodeByName` devolvem essa forma.
- Dados: tabela `data.municipalities` (`spec/data/municipalities.json`), 5.571 linhas, colunas `code`, `name`, `uf`, ordenadas por código. `dataVersion` 2025-12-31 (R8).

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `municipality.R1` | O código do IBGE tem 7 dígitos ASCII. Os 5.571 códigos da DTB 2025 têm 7 dígitos, e os dois primeiros são o código da UF | getByCode, getCodeByName, data.municipalities | `ibge-dtb-2025` (planilha `DTB_Municípios`, coluna H, linhas 8 a 5578); `dr-a16` (seção A16, Tier 2) | official | read |
| `municipality.R2` | `getCodeByName` exige a UF. UF que não atende C-NORM-9, ou que não é uma das 27 siglas, dá `invalid_argument`. DEC-45 | getCodeByName | C-SIG-9; C-NORM-9; C-ERR-1; `ibge-localidades-api` (`/estados`) | convention | - |
| `municipality.R3` | Antes de comparar, o nome passa por três passos, nesta ordem: (1) `trim` (C-NORM-2); (2) cada sequência de caracteres de espaço de C-NORM-2 dentro do nome vira um espaço U+0020; (3) cada letra com acento da tabela de C-NORM-10 vira a letra sem acento, e cada letra ASCII A-Z vira minúscula, junto com as letras da tabela. Os dois lados (entrada e dados) passam pelo mesmo passo. Sem NFD: letra decomposta não dobra. Letra fora do ASCII e da tabela não muda de caixa | getCodeByName | DEC-45 (ignora caixa, acento e espaço extra); C-NORM-2; C-NORM-10 (DEC-77) | convention | - |
| `municipality.R4` | Dentro de uma UF, o nome normalizado (R3) casa com no máximo um município. Conferido na DTB 2025: 5.571 linhas, nenhum par colide na mesma UF, mesmo sem acento e sem caixa | getCodeByName | Nenhuma fonte define isso. Conferido na planilha (Pontos em aberto, item 4) | convention | - |
| `municipality.R5` | Chave bem formada sem casamento dá `none` (C-NULL-1). Também dão `none`: nome que fica vazio depois do `trim`, nome que não é texto, nome com mais de 256 pontos de código no texto antes do `trim` (C-NORM-8) e nome com caracteres que não aparecem em nenhum município (dígitos, pontuação). O nome nunca gera erro, como o código em R7 | getCodeByName | C-NULL-1; C-NORM-1; C-NORM-8; C-ERR-1 | convention | - |
| `municipality.R6` | O resultado de `getCodeByName` é o código de 7 dígitos como texto, ou `none`. DEC-45 | getCodeByName | DEC-45; C-NULL-1; tabela de tipos da seção 1 (`lookup`: `T` é registro ou texto) | convention | - |
| `municipality.R7` | `getByCode`: o `trim` (C-NORM-2) e a retirada dos espaços (C-NORM-3, DEC-155) vêm primeiro; outros separadores não são tirados: `3550.308` é `none`. Depois, se o resultado não são exatamente 7 dígitos ASCII (C-NORM-4), a chave é malformada e o resultado é `none`. Código de 7 dígitos que não está na tabela também dá `none`. Nunca dá erro (C-NULL-1) | getByCode | C-NORM-2; C-NORM-4; C-NULL-1 | convention | - |
| `municipality.R8` | A tabela `data.municipalities` tem uma linha por município da planilha DTB 2025 (5.571 linhas), com `code` (código como publicado), `name` (nome como publicado, sem edição) e `uf` (sigla, R9). Ordem: código ascendente (C-NULL-2). `dataVersion` 2025-12-31 (data-base da planilha) | getByCode, getCodeByName | `ibge-dtb-2025` (planilha `DTB_Municípios`, linhas 8 a 5578) | official | read |
| `municipality.R9` | A coluna `uf` é a sigla da UF cujo `id` em `/estados` é igual aos dois primeiros dígitos do código do município (ex.: `id` 35 é SP). Os nomes de UF da planilha conferem com os nomes de `/estados` nas 27 UFs | getByCode, getCodeByName, data.municipalities | `ibge-localidades-api` (`/estados`, campos `id` e `sigla`); `ibge-dtb-2025` (planilha, colunas A e B) | official | read |
| `municipality.R10` | `list` devolve cada linha de `data.municipalities`: os 5.571 municípios da planilha DTB 2025, cada um como `MunicipalityInfo` (`code`, `name`, `uf`), ordenados por `code` crescente. Sem filtro. O primeiro código é `1100015` (Alta Floresta D'Oeste, RO) e o último é `5300108` (Brasília, DF) | list | `ibge-dtb-2025` (planilha, 5.571 linhas); R8; `anatel-pgcn` (os mesmos 5.571 códigos, conferido em 2026-12-22) | official | read |
| `municipality.R11` | `listByAreaCode` recebe um DDD (com trim, e sem os espaços, C-NORM-2, C-NORM-3, DEC-155). Valor que não é um dos 67 códigos do `areaCode.R1` levanta `invalid_input`. Caso contrário, devolve o `MunicipalityInfo` de cada município vigente cujo DDD é esse código (`areaCode.R2`), ordenado por `code` crescente. Um DDD que cobre duas UFs devolve os municípios das duas (`61`: 13 linhas, DF 1 e GO 12; `42`: 57 linhas, PR 56 e SC 1) | listByAreaCode | `anatel-pgcn` (`CN`, `VIGENTE`, ver `areaCode.R2`, R4, R6); `ibge-dtb-2025` (nome e UF da R8); DEC-139 | official | read |
| `municipality.R12` | O DDD de cada município vem do `anatel-pgcn`, e o nome e a UF vêm do `ibge-dtb-2025`. Os dois conjuntos de 5.571 códigos são iguais, então todo município da R10 tem um DDD e toda linha de DDD liga a um município | list, listByAreaCode | `anatel-pgcn`; `ibge-dtb-2025` (conferido nos arquivos, 2026-12-22); DEC-139 | official | read |

Não há regra que calcule ou confira o 7º dígito do código (Pontos em aberto, item 10). `getByCode` e `getCodeByName` devolvem os códigos da tabela como estão.

## Casos de borda

- `""` e `"   "` como nome, na UF SP: `none` (R5). Convenção.
- Nome com 257 pontos de código: `none` (R5, C-NORM-8). Nome com 256 pontos de código que não casa: `none` (R5).
- `"São Paulo"`, `"Sao Paulo"`, `"SÃO PAULO"`, `"  sao   PAULO "` e `"São  Paulo"` (dois espaços), com UF SP: mesmo código, 3550308 (R3, DEC-45).
- `"Goiânia"` com o til como letra separada (`a` seguida de U+0303): `none`, porque não há NFD (R3, C-NORM-10).
- `"Sant’Ana do Livramento"` com apóstrofo curvo (U+2019): `none`. Decisão pendente (Pontos em aberto, item 2).
- `"Ji Paraná"` com espaço no lugar do hífen: `none`. Decisão pendente (Pontos em aberto, item 3).
- `"Pau D'Arco"` existe em PA (1505551) e em TO (1716307). A UF decide.
- Nome real na UF errada, como `"São Paulo"` com UF `RJ`: `none` (R4, R5).
- UF `XX`, `"sp1"` ou `"S P"`: `invalid_argument` (R2, C-NORM-9).
- `getByCode` com `" 3550308 "`: 3550308 (R7, trim). Com `"3550.308"`, `"355030"`, `"35503080"`, `"355030A"` ou dígitos largos (`"３５５０３０８"`): `none` (R7).
- `getByCode("9999999")`: `none` (R7, R8). Código de 7 dígitos sem linha na DTB.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `getByCode("3550308")` | getByCode | `{code: "3550308", name: "São Paulo", uf: "SP"}` | R1, R7, R8, R9 | official | `ibge-dtb-2025`, planilha `DTB_Municípios`, linha 3839 |
| `getByCode("5300108")` | getByCode | `{code: "5300108", name: "Brasília", uf: "DF"}` | R8, R9 | official | `ibge-dtb-2025`, linha 5578 |
| `getByCode(" 3550308 ")` | getByCode | igual a São Paulo | R7 | derived | R7 (trim) |
| `getByCode("9999999")` | getByCode | `none` | R7, R8 | derived | Código sem linha na planilha |
| `getByCode("355030")` | getByCode | `none` | R7 | convention | C-NULL-1 |
| `getByCode("355030A")` | getByCode | `none` | R7 | convention | C-NORM-4 |
| `getByCode(null)` | getByCode | `none` | R7 | convention | C-NULL-1, C-NORM-1 |
| `getCodeByName("São Paulo", "SP")` | getCodeByName | `"3550308"` | R1, R4, R6, R8, R9 | official | `ibge-dtb-2025`, linha 3839 |
| `getCodeByName("Sao Paulo", "SP")` | getCodeByName | `"3550308"` | R3 | derived | R3 (acento dobrado) |
| `getCodeByName("  sao   PAULO ", "sp")` | getCodeByName | `"3550308"` | R2, R3 | derived | R2, R3 (caixa, espaço, UF minúscula) |
| `getCodeByName("São  Paulo", "SP")` | getCodeByName | `"3550308"` | R3 | derived | R3 (espaço interno) |
| `getCodeByName("Brasília", "DF")` | getCodeByName | `"5300108"` | R8 | official | `ibge-dtb-2025`, linha 5578 |
| `getCodeByName("Goiânia", "GO")` | getCodeByName | `"5208707"` | R8 | official | `ibge-dtb-2025`, linha 5426 |
| `getCodeByName("Goiania", "GO")` | getCodeByName | `"5208707"` | R3 | derived | R3 (acento dobrado) |
| `getCodeByName("Ji-Paraná", "RO")` | getCodeByName | `"1100122"` | R8 | official | `ibge-dtb-2025`, linha 31 |
| `getCodeByName("Pau D'Arco", "PA")` | getCodeByName | `"1505551"` | R4, R8 | official | `ibge-dtb-2025`, linha 249 |
| `getCodeByName("Pau D'Arco", "TO")` | getCodeByName | `"1716307"` | R4, R8 | official | `ibge-dtb-2025`, linha 412 |
| `getCodeByName("Pau d'Arco", "PA")` | getCodeByName | `"1505551"` | R3 | derived | R3 (caixa) |
| `getCodeByName("Sant'Ana do Livramento", "RS")` | getCodeByName | `"4317103"` | R8 | official | `ibge-dtb-2025`, linha 4985 |
| `getCodeByName("Sant’Ana do Livramento", "RS")` | getCodeByName | `none` | R3 | convention | Apóstrofo curvo não dobra (pendente, item 2) |
| `getCodeByName("Ji Paraná", "RO")` | getCodeByName | `none` | R3 | convention | Espaço no lugar do hífen não casa (pendente, item 3) |
| `getCodeByName("Goiânia" com til decomposto, "GO")` | getCodeByName | `none` | R3 | convention | Sem NFD (C-NORM-10) |
| `getCodeByName("São Paulo", "RJ")` | getCodeByName | `none` | R4, R5 | derived | Sem São Paulo na lista de RJ |
| `getCodeByName("Cidade Inexistente", "SP")` | getCodeByName | `none` | R5 | derived | Sem linha na planilha |
| `getCodeByName("São Paulo", "XX")` | getCodeByName | erro `invalid_argument` | R2 | convention | C-NORM-9 |
| `getCodeByName("", "SP")` | getCodeByName | `none` | R5 | convention | C-NULL-1 |
| `getCodeByName(null, "SP")` | getCodeByName | `none` | R5 | convention | C-NULL-1, C-NORM-1 |
| `getCodeByName("", "XX")` | getCodeByName | erro `invalid_argument` | R2, R5 | convention | C-SIG-12: a UF vem antes do nome |

## Pontos em aberto

1. **Licença da DTB.** Resolvido (DEC-66): o arquivo `DTB_2025.zip` não traz licença embutida, mas os dados são dados abertos públicos do Brasil (Decreto nº 8.777/2016, Art. 2º III e Art. 3º IV; LAI Lei nº 12.527/2011, Art. 8º §3º II–III; Lei nº 9.610/1998, Art. 8º IV; precedentes territoriais do IBGE em CC BY 4.0). Uso comercial, redistribuição e reformatação em pacotes MIT são permitidos mediante atribuição. Atribuição registrada em `NOTICE` na raiz do repositório (`Fonte: IBGE — Divisão Territorial Brasileira (DTB) 2025 e API de Localidades`).
2. **Apóstrofo curvo (U+2019).** Pendente de decisão DEC-86. Recomendação: não dobrar. C-NORM-10 dobra só acentos, pela tabela, e nada mais. Os dados usam só o apóstrofo reto (U+0027), então `’` dá `none`. Opção: dobrar `’` para `'` no passo 3 de R3.
3. **Hífen e espaço.** Pendente de decisão DEC-86. Recomendação: não trocar hífen por espaço. A DTB escreve `Ji-Paraná` e `Olhos-d'Água` com hífen. Opção: tratar hífen e espaço como o mesmo caractere no passo 3 de R3.
4. **Dois municípios com o mesmo nome na mesma UF.** Não há caso na DTB 2025: R4 vale. Recomendação: o build do `core` falha se uma versão futura trouxer colisão, assim R4 vale sempre. Se alguma versão precisar de regra para colisão (pendente de decisão DEC-86), as opções são `none`, o menor código, ou um erro novo. Hoje não há regra para isso.
5. **Coluna do Anatel (resolvido).** O `CO_MUNICIPIO` do `pgcn.zip` é o código IBGE de 7 dígitos: os 5.571 códigos vigentes são iguais ao conjunto do DTB 2025 (R12). Não afeta `getByCode` nem `getCodeByName`.
6. **`listByAreaCode` (resolvido).** Especificado na R11, com as regras de DDD de `areaCode` (DEC-139).
7. **Data de versão.** `dataVersion` é 2025-12-31, a data-base impressa na planilha. C-VER-3 fala em data de publicação. A publicação (30/03/2026) vem só de `dr-partd`, Tier 2. Confirmar qual usar. Se for a publicação, troca-se só o campo `dataVersion`.
8. **Fonte alternativa.** Resolvido: `data.municipalities` vem só da planilha DTB. A API de localidades entra só para as siglas (R9).
9. **`list` (resolvido).** A R10 define a lista como as 5.571 linhas da planilha DTB 2025, em ordem de código. Os casos afirmam a contagem, o primeiro código e o último código.
10. **Dígito 7 do código.** Uma revisão diz que o 7º dígito é verificador: pesos 1,2,1,2,1,2 nos seis primeiros dígitos, soma dos dígitos de cada produto, DV = (10 − total mod 10) mod 10. A fórmula confere 5.562 dos 5.571 códigos. Os 9 que não batem: 2201919, 2201988, 2202251, 2611533, 3117836, 3152131, 4305871, 5203939, 5203962. Por isso nenhuma função confere o dígito. Nenhuma fonte com o texto da regra foi lida.
