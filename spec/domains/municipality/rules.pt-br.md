# Município (`municipality`)

> Catálogo (gerado, não editar): família `territory` · `municipality.getByCode` (pendente), `municipality.getCodeByName` (pendente), `municipality.list` (pendente), `municipality.listByAreaCode` (pendente)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A Divisão Territorial Brasileira (DTB) do IBGE lista as UFs, os municípios, os distritos e os subdistritos. Cada município tem um código do IBGE de 7 dígitos. Usamos a DTB 2025 como fonte de nomes e códigos. Os arquivos ainda não foram lidos, então nenhum código foi conferido (R1, R4).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `ibge-dtb-2025` | IBGE, Divisão Territorial Brasileira 2025 | 1 | Listagem em `dr-partd` (Parte D, publicada em 30/03/2026) | cited | Zip `DTB_2025.zip` com 8 arquivos (municípios, distritos, subdistritos; .ods e .xls). A listagem foi confirmada. Os arquivos não foram lidos. |
| `ibge-localidades-api` | IBGE, API de localidades | 1 | `/estados` (UFs); `/estados/35/municipios` (municípios) | read | A rota de municípios respondeu 200, em JSON, 284 KB. O conteúdo não foi lido. Possível fonte alternativa (Pontos em aberto, item 6). A lista de UFs foi lida. |
| `anatel-pgcn` | Anatel, `pgcn.zip` | 1 | `pgcn.zip` (arquivo município para CN) | read | Cabeçalho confirmado: `CO_MUNICIPIO, SG_UF, NO_UF, NO_MUNICIPIO, CN, DT_INICIO_VIGENCIA, DT_FIM_VIGENCIA`. UTF-8 com BOM. Serve para `listByAreaCode`, que ainda não tem doc de comportamento. O catálogo a lista para `getCodeByName`, mas ela não define o casamento por nome. |
| `dr-a16` | Compilação secundária de pesquisa (dez/2026), A16 chaves NF-e/NFS-e | 2 | Seção A16 | read | Diz que o cMun do IBGE tem 7 dígitos, na chave da NFS-e. É a única leitura que temos sobre o tamanho do código. Tier 2. |

O que as fontes **não** resolvem: os códigos de cada município (a DTB não foi lida), a regra de casamento por nome (nenhuma fonte), e se o `CO_MUNICIPIO` do Anatel é o código IBGE (Pontos em aberto, item 5).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `municipality.getCodeByName` | lookup · **pendente** | `(name: string, uf: string) -> string \| none` (proposta, ver Pontos em aberto, item 3) | nenhuma | `invalid_argument` (UF); `invalid_input` (nome vazio ou com mais de 256 caracteres); `none` (sem casamento) |
| `municipality.getByCode` | lookup · **pendente** | sem doc de comportamento ainda | | |
| `municipality.list` | list · **pendente** | sem doc de comportamento ainda | | |
| `municipality.listByAreaCode` | list · **pendente** | sem doc de comportamento ainda | | |

A UF é argumento explícito (C-SIG-9). Sem ela, o nome não tem sentido: nomes de município se repetem entre UFs.

## Normalização

- Nome (convenção, sem fonte; R3): `trim` (C-NORM-2); espaços internos viram um; caixa e acentos dobrados pela tabela de C-NORM-10 (DEC-77).
- Caracteres aceitos num nome: nenhuma fonte que temos define isso (Pontos em aberto, item 2).
- UF: C-NORM-9. Duas letras ASCII, sem diferença de caixa, sem espaços. Tem de ser uma das UFs da lista de estados do IBGE (`ibge-localidades-api`).
- Código: 7 dígitos ASCII (R1). Forma canônica: os 7 dígitos, sem separador.
- Versão de dados: DTB 2025, publicada em 30/03/2026 (`dr-partd`, Parte D). C-VER-3 pede esse `dataVersion` quando o arquivo for lido.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `municipality.R1` | O código de município do IBGE tem 7 dígitos ASCII | getCodeByName | `dr-a16` (seção A16, cMun com 7 posições); `ibge-dtb-2025` (códigos não conferidos) | consensus | cited |
| `municipality.R2` | `getCodeByName` exige a UF. UF que não atende C-NORM-9, ou que não é uma UF do IBGE, devolve `invalid_argument` | getCodeByName | C-SIG-9; C-NORM-9; C-ERR-1 (`invalid_argument`); `ibge-localidades-api` (lista de UFs) | convention | - |
| `municipality.R3` | Antes de comparar, o nome passa por: `trim`; espaços internos viram um; caixa e acentos dobrados pela tabela de C-NORM-10 (DEC-77) | getCodeByName | Nenhuma fonte. Convenção proposta. C-NORM-5 manda cada domínio declarar a regra de caixa, e aqui a escolha é desta biblioteca | convention | - |
| `municipality.R4` | Dentro de uma UF, o nome normalizado casa com no máximo um município | getCodeByName | Nenhuma fonte ainda. `ibge-dtb-2025` não conferido | convention | unconfirmed |
| `municipality.R5` | Nome bem formado sem casamento: `none` (C-NULL-1). Nome bem formado é o que não é vazio depois de `trim` e tem até 256 caracteres. Nome vazio ou longo: `invalid_input` | getCodeByName | C-NULL-1; C-NORM-8; C-ERR-1 | convention | - |
| `municipality.R6` | O resultado é o código de 7 dígitos como texto | getCodeByName | Proposta. A tabela de tipos (seção 1, `lookup`) diz `Record \| none` (conflito, ver Pontos em aberto, item 3) | convention | - |

O 7º dígito do código do IBGE seria um dígito verificador (ponto em aberto 10). Nenhuma regra aqui calcula ou confere esse dígito: `getCodeByName` devolve os códigos da tabela da DTB como estão.

## Casos de borda

- `""` e `"   "`: `invalid_input` (R5). Convenção.
- Nome com mais de 256 caracteres: `invalid_input` (R5, C-NORM-8). Convenção.
- `"Sao Paulo"`, `"São Paulo"` e `"  sao   PAULO "` (com a mesma UF): mesmo resultado (R3). Convenção. O código depende da DTB.
- Nome real em outra UF que não tem município com esse nome: `none` (R4, R5). Depende da DTB.
- UF `XX`, `"sp1"` ou `"S P"`: `invalid_argument` (R2, C-NORM-9). Convenção.
- Nome com dígitos (`"Sao Paulo 2"`): a regra de caracteres ainda não existe. Ver Pontos em aberto, item 2.
- Dois municípios com o mesmo nome dentro de uma UF: se existir, R4 não vale. Ver Pontos em aberto, item 4.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `getCodeByName("Cidade Inexistente", "SP")` | getCodeByName | `none` | R5 | convention | Nome bem formado sem casamento. Conferir na DTB |
| `getCodeByName("Sao Paulo", "XX")` | getCodeByName | erro `invalid_argument` | R2 | convention | C-NORM-9 |
| `getCodeByName("", "SP")` | getCodeByName | erro `invalid_input` | R5 | convention | C-NORM-8 |
| `getCodeByName("  sao   PAULO ", "sp")` | getCodeByName | código de São Paulo na DTB (pendente) | R2, R3 | convention | Nenhuma fonte traz o código ainda. Preencher quando a DTB for lida |
| `getCodeByName("Sao Paulo", "RJ")` | getCodeByName | `none` se não houver município com esse nome no RJ (pendente) | R4, R5 | convention | Pendente de DTB |

Nenhuma fonte que temos traz código de município, então os exemplos que devolvem código estão pendentes. Nenhum código é inventado aqui.

## Pontos em aberto

1. **Sem selo `official` até ler a DTB.** `ibge-dtb-2025` está `cited` ("Files not parsed"), então nenhum código foi conferido. O catálogo marca as funções de município como pendentes.
2. **Regras de nome (R3, R4).** Em aberto: quais caracteres um nome pode ter? Caixa, acentos, espaços, hífen, apóstrofo e dígitos não são definidos por nenhuma fonte. A proposta de R3 cobre só caixa, acentos e espaços.
3. **Tipo do retorno (R6).** Em aberto: o resultado deve ser o código como texto (a proposta atual) ou um `Record` com `ibgeCode` (C-NAME-5)? A tabela de tipos (seção 1, `lookup`) diz `Record \| none`, o que conflita com a proposta e com a convenção.
4. **Nome repetido na mesma UF.** Em aberto: o que acontece quando dois municípios têm o mesmo nome dentro de uma UF? Não sabemos se isso ocorre. C-ERR-1 não tem tipo de erro para ambiguidade. Opções: devolver o primeiro, lançar erro, ou devolver lista. Decidir depois de ler a DTB.
5. **Coluna do Anatel.** Em aberto: o `CO_MUNICIPIO` do Anatel é o código IBGE de 7 dígitos? Só o cabeçalho do `pgcn.zip` foi lido. `getCodeByName` não usa essa coluna; `listByAreaCode` usa. Confirmar ao ler o CSV.
6. **Fonte alternativa.** Em aberto: a DTB, a API de localidades, ou as duas alimentam `data.municipalities`? A rota `/estados/{UF}/municipios` da API de localidades respondeu 200 em JSON, mas o conteúdo não foi lido. O catálogo lista só `ibge-dtb-2025`.
7. **Exemplos com código estão pendentes.** Sem a DTB lida, nenhum código de município pode ir para a doc como exemplo verificado.
8. **Versão de dados.** DTB 2025 (publicada em 30/03/2026) entra como `dataVersion` (C-VER-3) quando o arquivo for lido.
9. **Funções sem regras.** `getByCode`, `list` e `listByAreaCode` ainda não têm regras nesta doc.
10. **Dígito verificador do IBGE.** Uma revisão informa que o dígito 7 é verificador: pesos 1,2,1,2,1,2 nos dígitos 1-6, soma dos algarismos de cada produto, DV = (10 − total mod 10) mod 10. Confere com 3550308 (São Paulo), 3304557 (Rio de Janeiro) e 5300108 (Brasília). Nenhuma fonte foi lida para isso (candidatas: a documentação da DTB, o MOC da NF-e). Não confirmado. Em aberto: alguma função deve conferir esse dígito quando uma fonte for lida?
