# IBGE (`ibge`)

> Catálogo (gerado, não editar): família `apis` · `ibge.listStates` (official, read), `ibge.listRegions` (consensus, cited), `ibge.listMunicipalities` (consensus, cited), `ibge.getMunicipality` (consensus, cited), `ibge.getCnae` (consensus, unconfirmed)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O IBGE (Instituto Brasileiro de Geografia e Estatística) publica a lista territorial do Brasil: 27 estados (UF), 5 regiões e os municípios. Município tem código IBGE de 7 dígitos, e estado tem código de 2 dígitos. O IBGE também publica a CNAE, a classificação nacional de atividades econômicas, até o nível de subclasse (7 dígitos). Este domínio cobre cinco chamadas a duas APIs públicas: a API de localidades (`/api/v1/localidades`) e a API da CNAE (`/api/v2/cnae`). Nenhuma das duas precisa de chave. Os dois são clientes de rede do pacote `apis` (DEC-52, DEC-79).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `ibge-localidades-api` | API de localidades do IBGE (`servicodados.ibge.gov.br/api/v1/localidades`) | 1 | `/estados`: `spec/evidence/ibge-localidades-api.json` (27 itens). `/regioes`, `/estados/{UF}/municipios`, `/municipios/{código}`: fora de evidence | read (`/estados`); cited (os outros) | A cópia em evidence traz só a resposta dos estados. Os outros caminhos foram gravados ao vivo em 2026-12-20 (fixtures). |
| `ibge-cnae-api` | API CNAE do IBGE, subclasses (`servicodados.ibge.gov.br/api/v2/cnae`) | 1 | Lista `/subclasses`: `spec/evidence/ibge-cnae-api.json` (1332 itens). `/subclasses/{código}`: só ao vivo | read (lista); unconfirmed (caminho único) | O registro de `4929902` na lista é igual à resposta ao vivo do caminho único (2026-12-20). Todos os 1332 ids têm 7 dígitos. |
| `dr-parte` | Compilação secundária de pesquisa (dez. 2026), Parte E APIs públicas | 2 | Catálogo Técnico, linha IBGE Localidades | cited | Traz a URL base da API de localidades e diz que o serviço é estável e versionado. Não traz a forma das respostas, nem os termos de CORS ou de cache. |

Todas as fixtures em `fixtures/` foram gravadas ao vivo com curl em 2026-12-20, exceto `estados-503-synthetic` e `estados-302-synthetic`, que são sintéticas.

O que as fontes **não** resolvem: a resposta do caminho de uma subclasse, a resposta dos caminhos de regiões e de municípios (vistas só ao vivo), e o que a API responde para um código malformado ou desconhecido (visto ao vivo em dois casos). Essas regras estão marcadas como `cited` ou `unconfirmed`. Os arquivos DTB 2025 do IBGE (`ibge-dtb-2025`) listam os códigos dos municípios, mas não foram lidos, então não são usados aqui.

## Funções

| Id da spec | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `ibge.listStates` | network (`apis`) | `(options?) -> list<State>`, onde `State = { ibgeCode: string, uf: string, name: string, region: Region }` e `Region = { ibgeCode: string, code: string, name: string }` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `ibge.listRegions` | network (`apis`) | `(options?) -> list<Region>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `ibge.listMunicipalities` | network (`apis`) | `(uf: uf, options?) -> list<Municipality>`, onde `Municipality = { ibgeCode: string, name: string, uf: string }` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `ibge.getMunicipality` | network (`apis`) | `(code: string, options?) -> optional<Municipality>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `ibge.getCnae` | network (`apis`) | `(code: string, options?) -> optional<CnaeSubclass>`, onde `CnaeSubclass = { code: string, description: string, classCode: string, observations: list<string> }` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |

## Normalização

- `uf` (`listMunicipalities`): C-NORM-9. Aparado, duas letras ASCII, sem diferença de maiúsculas, uma das 27 siglas. A forma canônica é maiúscula, e é ela que vai para a URL (R1).
- `code` (`getMunicipality`, `getCnae`): aparado e com os espaços tirados (C-NORM-2, C-NORM-3, DEC-155), depois exatamente 7 dígitos ASCII (C-NORM-4). Outros separadores não saem: uma CNAE formatada, como `49.29-9-02`, gera `invalid_argument` (Pontos em aberto, 1) (R2).
- Ids de registro (`ibgeCode`, `code` de subclasse): a API manda números ou textos. O registro guarda tudo como texto, porque são identificadores (C-NORM-1). `State.uf`, `Municipality.uf` e `Region.code` são as siglas de letras.
- Nada mais é normalizado. Os nomes voltam como a API manda.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `ibge.R1` | O argumento `uf` é aparado, tem duas letras ASCII (sem diferença de maiúsculas) e é uma das 27 siglas. Qualquer outro valor gera `invalid_argument` (campo `uf`) antes de qualquer requisição (C-NORM-9) | listMunicipalities | C-NORM-9; C-ERR-2 | convention | n/a |
| `ibge.R2` | O argumento `code` de `getMunicipality` e de `getCnae` é aparado, tem os espaços tirados (C-NORM-2, C-NORM-3, DEC-155) e depois tem exatamente 7 dígitos ASCII (C-NORM-4). Valor com mais de 256 pontos de código é recusado do mesmo jeito, antes do corte, da remoção dos espaços ou de qualquer requisição (C-NORM-8). Qualquer outro valor gera `invalid_argument` (campo `code`) antes de qualquer requisição. A checagem é necessária: a API respondeu 200 com `[]` para o código malformado `abc` (ao vivo, 2026-12-20). Ela checa só a forma, não um dígito verificador (Pontos em aberto, 2) | getMunicipality, getCnae | C-NORM-2, C-NORM-4; C-ERR-2 | convention | n/a |
| `ibge.R3` | `listStates` faz GET em `{baseUrl}/api/v1/localidades/estados`. A resposta é uma lista de 27 objetos `{id, sigla, nome, regiao}` | listStates | `ibge-localidades-api`, URL `/estados` e seu corpo com 27 itens (`spec/evidence/ibge-localidades-api.json`) | official | read |
| `ibge.R4` | `listRegions` faz GET em `{baseUrl}/api/v1/localidades/regioes`. A resposta é uma lista de 5 objetos `{id, sigla, nome}` | listRegions | `ibge-localidades-api`, URL `/regioes` (fora de evidence; ao vivo, fixture `regioes`, 2026-12-20) | consensus | cited |
| `ibge.R5` | `listMunicipalities` faz GET em `{baseUrl}/api/v1/localidades/estados/{UF}/municipios`, com a UF em maiúsculas. `getMunicipality` faz GET em `{baseUrl}/api/v1/localidades/municipios/{código}` | listMunicipalities, getMunicipality | `ibge-localidades-api`, caminhos de municípios (fora de evidence; ao vivo, fixtures `municipios-rr` e `municipio-boa-vista`) | consensus | cited |
| `ibge.R6` | `getCnae` faz GET em `{baseUrl}/api/v2/cnae/subclasses/{código}`. A lista de subclasses em evidence tem a mesma forma, mas o caminho com código só foi visto ao vivo (fixture `cnae-4929902`) | getCnae | `ibge-cnae-api`, URL `/subclasses` (lista em evidence); caminho com código: ao vivo, fixture `cnae-4929902` | consensus | unconfirmed |
| `ibge.R7` | Região: `{ibgeCode: id como texto, code: sigla, name: nome}`. Estado: `{ibgeCode: id como texto, uf: sigla, name: nome, region: a Região de regiao}` | listStates, listRegions | `ibge-localidades-api`, corpo de `/estados` (`spec/evidence/ibge-localidades-api.json`) | official | read |
| `ibge.R8` | Município: `{ibgeCode: id como texto, name: nome, uf: sigla da UF em regiao-imediata.regiao-intermediaria.UF}`. A mesma forma vem da lista e do código. Não use `microrregiao`: em 2026-12-20 ela vinha `null` em 1 dos 5.571 municípios (5101837, Boa Esperança do Norte, MT) | listMunicipalities, getMunicipality | `ibge-localidades-api`, corpos de `/estados/RR/municipios`, `/municipios/1400100` e `/municipios/5101837` (ao vivo, fixtures; fora de evidence) | consensus | cited |
| `ibge.R9` | Subclasse CNAE: `{code: id, description: descricao, classCode: id da classe (classe), observations: observacoes}` | getCnae | `ibge-cnae-api`, item `4929902` da lista (`spec/evidence/ibge-cnae-api.json`), igual à resposta ao vivo | official | read |
| `ibge.R10` | Ordem das listas (C-NULL-2): `listStates` por `uf`, `listRegions` por `code`, `listMunicipalities` por `ibgeCode`, em ordem de texto. Isso muda a ordem da API, que para os estados é por código do IBGE | listStates, listRegions, listMunicipalities | C-NULL-2 | convention | n/a |
| `ibge.R11` | Sem resultado: para um código bem formado e desconhecido, `getMunicipality` e `getCnae` recebem 200 com `[]` e devolvem none (C-NULL-1). Para uma UF válida, nenhum teste viu lista vazia; se a API devolver uma, o resultado é a lista vazia (C-NULL-2) | getMunicipality, getCnae, listMunicipalities | checagem ao vivo, fixtures `municipio-inexistente` (`9999999`) e `cnae-inexistente` (`0000000`), 2026-12-20. Nenhum texto de fonte | convention | unconfirmed |
| `ibge.R12` | Erros (C-ERR-2): falha de conexão gera `network`; tempo esgotado gera `timeout`; 404 gera `not_found`; 429 gera `rate_limited` com `retryAfter` do `Retry-After` (segundos ou data HTTP, em segundos); 5xx gera `upstream`; qualquer outro status, 3xx incluído, gera `upstream` (o cliente nunca segue redirecionamento, C-NET-6); um corpo fora da forma de R3 a R9 gera `upstream`. `auth` não se aplica: as APIs não usam chave | todas as funções de rede | C-ERR-2; C-NET-3 | convention | n/a |
| `ibge.R13` | GET tenta de novo no máximo 2 vezes, só em `network`, `timeout`, 502, 503 e 504, esperando 1 s e depois 2 s (C-NET-3) | todas as funções de rede | C-NET-3 | convention | n/a |
| `ibge.R14` | Opções do cliente (C-NET-2): `baseUrl` (padrão `https://servicodados.ibge.gov.br`), `timeout` (padrão 10 s), `userAgent` (padrão `brasil-interface/<versão>`). Não há chave. Opção desconhecida, `timeout` de 0 ou menos, `baseUrl` que não é uma URL `http` ou `https` absoluta ou tem um caractere fora de U+0021 a U+007E, um `?`, um `#` ou uma porta fora de 1 a 65535, ou `userAgent` vazio, só com espaços ou fora do ASCII imprimível, gera `invalid_argument` (C-OPT-1, C-NET-2). Uma `/` no fim de `baseUrl` é retirada (C-NET-2) | todas as funções de rede | C-NET-2; C-OPT-1 | convention | n/a |

Exemplo trabalhado de R2. `getMunicipality("abc")` nunca chega à API. Sem R2, a API responderia 200 com `[]`, a mesma resposta de um código bem formado e desconhecido, e quem chama não saberia se foi erro de digitação ou "não existe esse município".

Exemplo trabalhado de R10. A resposta dos estados lista as 27 UFs pelo código do IBGE, que começa em `11` (Rondônia). Depois de R10 a lista começa em `AC` (código IBGE `12`), depois `AL` (`27`), depois `AM` (`13`).

## Casos de borda

- `uf` `" rr "`: `RR`, a mesma lista de `RR` (R1, C-NORM-9).
- `uf` `"XX"`: `invalid_argument`, sem requisição (R1).
- `code` `"1400100"`: Boa Vista (R5, R8). Código `" 1400100 "`: o mesmo registro (R2, C-NORM-2).
- `code` `"5101837"`: Boa Esperança do Norte, `MT`. A resposta traz `microrregiao` `null`, e a UF vem de `regiao-imediata` (R8).
- `code` `"9999999"` (7 dígitos, desconhecido): none (R11).
- `code` `"abc"`: `invalid_argument`, sem requisição (R2). A API responderia `[]`.
- `code` `"140010"` (6 dígitos): `invalid_argument`, sem requisição (R2).
- CNAE `"4929902"`: o registro da subclasse (R6, R9). CNAE `"0000000"`: none (R11). CNAE `"492990"`: `invalid_argument`, sem requisição (R2).
- 503 em todas as tentativas: três chamadas (a primeira e duas novas tentativas), depois `upstream` (R12, R13). A fixture `estados-503-synthetic` é sintética: o status e o corpo foram escritos à mão.
- 302 para outro host: uma chamada, depois `upstream`. O cliente não segue o `Location` e não tenta de novo (R12, R13). A fixture `estados-302-synthetic` é sintética.
- 404 nesses caminhos: não visto ao vivo (os caminhos usados são fixos, então quem chama não consegue montar um caminho ruim). R12 mesmo assim mapeia qualquer 404 para `not_found`. Sem fixture.
- 429 com `Retry-After: 30`: `rate_limited` com `retryAfter` 30 (R12). Sem fixture.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| (nenhuma) | listStates | 27 estados, o primeiro `{ibgeCode "12", uf "AC", name "Acre", region {ibgeCode "1", code "N", name "Norte"}}`, o último `TO` | R3, R7, R10 | official | `ibge-localidades-api`, `/estados` (evidence) |
| (nenhuma) | listRegions | 5 regiões por código: `CO` (`5`), `N` (`1`), `NE` (`2`), `S` (`4`), `SE` (`3`) | R4, R7, R10 | derived | fixture `regioes`, gravada em 2026-12-20 |
| `RR` | listMunicipalities | 15 municípios, o primeiro `{ibgeCode "1400027", name "Amajari", uf "RR"}`, o último `{ibgeCode "1400704", name "Uiramutã", uf "RR"}` | R5, R8, R10 | derived | fixture `municipios-rr`, gravada em 2026-12-20 |
| ` rr ` | listMunicipalities | os mesmos 15 registros | R1, R5 | convention | fixture `municipios-rr`, C-NORM-9 |
| `XX` | listMunicipalities | erro `invalid_argument`, sem requisição | R1 | convention | fixture `sem-requisicao` (lista vazia) |
| `1400100` | getMunicipality | `{ibgeCode "1400100", name "Boa Vista", uf "RR"}` | R5, R8 | derived | fixture `municipio-boa-vista`, gravada em 2026-12-20 |
| ` 1400100 ` | getMunicipality | o mesmo registro | R2 | convention | fixture `municipio-boa-vista`, C-NORM-2 |
| `5101837` | getMunicipality | `{ibgeCode "5101837", name "Boa Esperança do Norte", uf "MT"}` | R5, R8 | derived | fixture `municipio-sem-microrregiao`, gravada em 2026-12-20 |
| `9999999` | getMunicipality | none | R11 | convention | fixture `municipio-inexistente`, gravada em 2026-12-20 |
| `abc` | getMunicipality | erro `invalid_argument`, sem requisição | R2 | convention | fixture `sem-requisicao` |
| `140010` | getMunicipality | erro `invalid_argument`, sem requisição | R2 | convention | fixture `sem-requisicao` |
| `4929902` | getCnae | `{code "4929902", description "TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO, INTERMUNICIPAL, INTERESTADUAL E INTERNACIONAL", classCode "49299", observations: 2 textos}` | R6, R9 | official | `ibge-cnae-api`, item `4929902` (evidence) |
| `0000000` | getCnae | none | R11 | convention | fixture `cnae-inexistente`, gravada em 2026-12-20 |
| `492990` | getCnae | erro `invalid_argument`, sem requisição | R2 | convention | fixture `sem-requisicao` |
| (nenhuma) | listStates, três respostas 503 | erro `upstream` | R12, R13 | convention | fixture `estados-503-synthetic` (sintética) |
| (nenhuma) | listStates, uma resposta 302 para `http://127.0.0.1` | erro `upstream`, uma requisição | R12 | convention | fixture `estados-302-synthetic` (sintética), C-NET-6 |
| `timeout: 0` | listStates | erro `invalid_argument`, sem requisição | R14 | convention | C-NET-2 |
| `baseUrl: servicodados.ibge.gov.br` | listStates | erro `invalid_argument`, sem requisição | R14 | convention | C-NET-2 |
| `baseUrl: ftp://servicodados.ibge.gov.br` | listStates | erro `invalid_argument`, sem requisição | R14 | convention | C-NET-2 |
| `userAgent: a`, uma quebra de linha, `X-Other: 1` | listStates | erro `invalid_argument`, sem requisição | R14 | convention | C-NET-2 |
| `baseUrl: https://servicodados.ibge.gov.br?a=1` | listStates | erro `invalid_argument`, sem requisição | R14 | convention | C-NET-2 |
| `baseUrl: http://[abc]:80` | listStates | erro `invalid_argument`, sem requisição | R14 | convention | C-NET-2 |
| `baseUrl: http://[::1]x:80` | listStates | erro `invalid_argument`, sem requisição | R14 | convention | C-NET-2 |
| `mode: strict` | listStates | erro `invalid_argument`, sem requisição | R14 | convention | C-OPT-1 |
| `baseUrl: https://servicodados.ibge.gov.br/` | listRegions | as mesmas 5 regiões | R4, R14 | convention | fixture `regioes`, C-NET-2 |

## Pontos em aberto

1. **Decisão pendente: CNAE formatada (DEC-90).** A API da CNAE recebe 7 dígitos (`4929902`). Os documentos costumam escrever `49.29-9-02`. Este documento recusa a forma formatada (R2). Opções: (a) aceitar e tirar antes `.`, `-` e espaços (C-NORM-3); (b) recusar, como agora. **Recomendação: (b).** Quem chama formata o código. A opção (a) são poucas linhas, se o Pietro quiser.
2. **Dígito verificador do código de município.** R2 checa só a forma (7 dígitos). Não consta das nossas fontes se o 7º dígito de um código de município do IBGE é um dígito verificador, então ele não é checado aqui. Um último dígito errado recebe none da API, se o código for desconhecido.
3. **Observações no registro da CNAE (escolha de produto).** O registro guarda as notas de escopo (`observacoes`), que são textos longos. A resposta também tem `atividades`, que não entra no registro. **Recomendação:** manter `observations` e deixar `atividades` de fora, porque as notas de escopo dizem a quem chama se a subclasse serve. O Pietro pode decidir de outro jeito.
4. **Fontes a arquivar.** As respostas de regiões, de municípios e do caminho único da CNAE foram vistas só ao vivo (fixtures). Para passar R4, R5, R6 e R8 para `read`, as respostas precisam de um registro em evidence. Os arquivos DTB 2025 (`ibge-dtb-2025`) dariam a lista de municípios sem a API, mas não foram lidos.
5. **Não reproduzido.** Respostas 5xx e 429 não foram vistas ao vivo. A fixture 503 é sintética, e o caso 429 não tem fixture. Nenhum 404 foi visto nesses caminhos.
6. **Ordem.** R10 ordena pelo código, o que é uma escolha (C-NULL-2). Nenhuma fonte que temos garante a ordem da API, então a ordenação deixa o resultado estável.
