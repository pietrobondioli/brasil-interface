# Município (`municipality`)

> Proveniência: **consensus** · Status da fonte: **report** · Família: `territory` · Catálogo: `municipality.getCodeByName` (esta fase); `municipality.getByCode`, `municipality.list`, `municipality.listByAreaCode` (fase posterior) · Status: ship
>
> O catálogo diz `official` e `read`. Os relatórios dizem outra coisa: a DTB não foi lida. Ver Pontos em aberto, item 1.
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A Divisão Territorial Brasileira (DTB) do IBGE lista as UFs, os municípios, os distritos e os subdistritos. Cada município tem um código do IBGE de 7 dígitos. Usamos a DTB 2025 como fonte de nomes e códigos. Os arquivos ainda não foram lidos, então nenhum código foi conferido (R1, R4).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `ibge-dtb-2025` | IBGE, Divisão Territorial Brasileira 2025 | 1 | `R/deep-research.txt` Parte D (linhas 1210-1220, publicada em 30/03/2026); `R/sources-5.md` linha 125 (URL nº 44) | report | Zip `DTB_2025.zip` com 8 arquivos (municípios, distritos, subdistritos; .ods e .xls). A listagem foi confirmada. Os arquivos não foram lidos. |
| `ibge-localidades-api` | IBGE, API de localidades | 1 | `R/apis.md` linha 23 (`/estados/35/municipios`); `R/sources-4.md` nº 13 (UFs) | read | A rota de municípios respondeu 200, em JSON, 284 KB. O conteúdo não foi lido. Possível fonte alternativa (Pontos em aberto, item 6). A lista de UFs foi lida. |
| `anatel-pgcn` | Anatel, `pgcn.zip` | 1 | `R/sources-5.md` linha 128 (URL nº 47); `R/summary.md` impacto 17 | read | Cabeçalho confirmado: `CO_MUNICIPIO, SG_UF, NO_UF, NO_MUNICIPIO, CN, DT_INICIO_VIGENCIA, DT_FIM_VIGENCIA`. UTF-8 com BOM. Serve para `listByAreaCode` (fase posterior). O catálogo a lista para `getCodeByName`, mas ela não define o casamento por nome. |
| `dr-a16` | Deep research, seção A16 (chaves NF-e e NFS-e) | 2 | `R/deep-research.txt` linha 487 | read | Diz que o cMun do IBGE tem 7 dígitos, na chave da NFS-e. É a única leitura lida sobre o tamanho do código. Tier 2. |

O que as fontes **não** resolvem: os códigos de cada município (a DTB não foi lida), a regra de casamento por nome (nenhuma fonte), e se o `CO_MUNICIPIO` do Anatel é o código IBGE (Pontos em aberto, item 5).

Não citar `sources-5.md` linha 36 ("Yes for codes") como prova de códigos. A mesma linha diz que os arquivos da DTB não foram lidos.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `municipality.getCodeByName` | lookup | `(name: string, uf: string) -> string \| none` (proposta, ver Pontos em aberto, item 3) | nenhuma | `invalid_argument` (UF); `invalid_input` (nome vazio ou com mais de 256 caracteres); `none` (sem casamento) |
| `municipality.getByCode` | lookup | behaviour doc: later phase | | |
| `municipality.list` | list | behaviour doc: later phase | | |
| `municipality.listByAreaCode` | list | behaviour doc: later phase | | |

A UF é argumento explícito (C-SIG-9). Sem ela, o nome não tem sentido: nomes de município se repetem entre UFs.

## Normalização

- Nome (convenção, sem fonte; R3): `trim` (C-NORM-2); espaços internos viram um; caixa ignorada; acentos ignorados.
- Caracteres aceitos num nome: nenhuma fonte lida define isso (Pontos em aberto, item 2).
- UF: C-NORM-9. Duas letras ASCII, sem diferença de caixa, sem espaços. Tem de ser uma das UFs da lista de estados do IBGE (`ibge-localidades-api`).
- Código: 7 dígitos ASCII (R1). Forma canônica: os 7 dígitos, sem separador.
- Versão de dados: DTB 2025, publicada em 30/03/2026 (`deep-research.txt`, Parte D). C-VER-3 pede esse `dataVersion` quando o arquivo for lido.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `municipality.R1` | O código de município do IBGE tem 7 dígitos ASCII | getCodeByName | `dr-a16` (`deep-research.txt` linha 487, cMun com 7 posições); `ibge-dtb-2025` (códigos não conferidos) | consensus | report |
| `municipality.R2` | `getCodeByName` exige a UF. UF que não atende C-NORM-9, ou que não é uma UF do IBGE, devolve `invalid_argument` | getCodeByName | C-SIG-9; C-NORM-9; C-ERR-1 (`invalid_argument`); `ibge-localidades-api` (lista de UFs) | convention | - |
| `municipality.R3` | Antes de comparar, o nome passa por: `trim`; espaços internos viram um; caixa ignorada; acentos ignorados | getCodeByName | Nenhuma fonte. Convenção proposta. C-NORM-5 manda cada domínio declarar caixa, e aqui a escolha é nossa | convention | - |
| `municipality.R4` | Dentro de uma UF, o nome normalizado casa com no máximo um município | getCodeByName | Nenhuma fonte lida. `ibge-dtb-2025` não conferido | convention | unconfirmed |
| `municipality.R5` | Nome bem formado sem casamento: `none` (C-NULL-1). Nome bem formado é o que não é vazio depois de `trim` e tem até 256 caracteres. Nome vazio ou longo: `invalid_input` | getCodeByName | C-NULL-1; C-NORM-8; C-ERR-1 | convention | - |
| `municipality.R6` | O resultado é o código de 7 dígitos como texto | getCodeByName | Proposta. A tabela de tipos (seção 1, `lookup`) diz `Record \| none` (conflito, ver Pontos em aberto, item 3) | convention | - |

Sem algoritmo de dígito: não há soma nem mapa de restos para mostrar.

## Casos de borda

- `""` e `"   "`: `invalid_input` (R5). Convenção.
- Nome com mais de 256 caracteres: `invalid_input` (R5, C-NORM-8). Convenção.
- `"Sao Paulo"`, `"São Paulo"` e `"  sao   PAULO "` (com a mesma UF): mesmo resultado (R3). Convenção. O código é pendente de DTB.
- Nome real em outra UF que não tem município com esse nome: `none` (R4, R5). Pendente de DTB.
- UF `XX`, `"sp1"` ou `"S P"`: `invalid_argument` (R2, C-NORM-9). Convenção.
- Nome com dígitos (`"Sao Paulo 2"`): a regra de caracteres não existe ainda. Ver Pontos em aberto, item 2.
- Dois municípios com o mesmo nome dentro de uma UF: se existir, R4 não vale. Ver Pontos em aberto, item 4.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `getCodeByName("Cidade Inexistente", "SP")` | getCodeByName | `none` | R5 | convention | Nome bem formado sem casamento. Conferir na DTB antes de fechar |
| `getCodeByName("Sao Paulo", "XX")` | getCodeByName | erro `invalid_argument` | R2 | convention | C-NORM-9 |
| `getCodeByName("", "SP")` | getCodeByName | erro `invalid_input` | R5 | convention | C-NORM-8 |
| `getCodeByName("  sao   PAULO ", "sp")` | getCodeByName | código de São Paulo na DTB (pendente) | R2, R3 | convention | Nenhum relatório traz o código. Preencher depois de ler a DTB |
| `getCodeByName("Sao Paulo", "RJ")` | getCodeByName | `none` se não houver município com esse nome no RJ (pendente) | R4, R5 | convention | Pendente de DTB |

Nenhum código de município aparece nos relatórios. Por isso os exemplos com código estão pendentes. Não inventei códigos.

## Pontos em aberto

1. **A DTB não foi lida, e o rótulo do catálogo não bate com isso.** O catálogo diz `official` e `read` para `municipality.getCodeByName` e para o pacote `data.municipalities`. O `sources.json` diz `report` para `ibge-dtb-2025`, com a nota "Files not parsed". O `sources-5.md` diz "Yes for codes" e, na mesma linha, "DTB files not parsed". Sem ler a DTB, os códigos não foram conferidos. O selo `official` só cabe depois dessa leitura. Pietro: decidir. Não mudei o catálogo.
2. **Regras de nome (R3, R4).** Caixa, acentos, espaços, hífen, apóstrofo e dígitos: nenhuma fonte define. A proposta de R3 é só isso. Pietro: confirmar ou trocar, e dizer quais caracteres um nome pode ter.
3. **Tipo do retorno (R6).** A tabela de tipos (seção 1, `lookup`) diz `Record \| none`. A proposta é o código como texto. Isso é conflito com a convenção, e não mudei a convenção. Pietro: escolher. Se a escolha for `Record`, o campo é `ibgeCode` (C-NAME-5).
4. **Nome repetido na mesma UF.** Não sabemos se acontece. C-ERR-1 não tem tipo de erro para ambiguidade. Opções: devolver o primeiro, lançar erro, ou devolver lista. Pietro decide depois de ler a DTB.
5. **`CO_MUNICIPIO` do Anatel é o código IBGE de 7 dígitos?** Só o cabeçalho do `pgcn.zip` foi lido. A coluna não é usada por `getCodeByName`, só por `listByAreaCode` (fase posterior). Confirmar ao ler o CSV.
6. **Fonte alternativa.** A rota `/estados/{UF}/municipios` da API de localidades respondeu 200 em JSON (`apis.md` linha 23). O conteúdo não foi lido. Pietro: decidir se a DTB, a API ou as duas entram em `data.municipalities` (o catálogo lista só `ibge-dtb-2025`).
7. **Exemplos com código estão pendentes.** Sem a DTB lida, nenhum código de município pode ir para a doc como exemplo verificado.
8. **Versão de dados.** DTB 2025 (publicada em 30/03/2026) entra como `dataVersion` (C-VER-3) quando o arquivo for lido.
9. **Fase posterior.** `getByCode`, `list` e `listByAreaCode` ficam sem regras nesta doc.
