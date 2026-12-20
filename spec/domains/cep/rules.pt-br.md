# CEP (`cep`)

> Proveniência: **consensus** · Status da fonte: **report** · Família: `territory` · Catálogo: `cep.isValid`, `cep.format`, `cep.generate`, `cep.getAddressInfo`, `cep.getInfoByAddress` (esta fase); `cep.parse`, `cep.getState` (fase posterior) · Status: ship (D2 nas operações de rede)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CEP é o código de endereçamento postal dos Correios. Tratamos como 8 dígitos, exibidos como `00000-000`. O relatório só leu o título do Guia de Endereçamento. Por isso o tamanho e a máscara ainda não estão confirmados (R1, R6).

Não há checagem de existência offline. Nenhuma fonte lida traz dígito verificador. Por isso `isValid` só confere a forma (R4, R5).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `correios-guia-enderecamento` | Guia de Endereçamento, Correios | 1 | `R/sources-4.md` linha 32 (URL nº 5); verdito em linha 113 (§5, linha cep) | report | Só o título foi lido. Não diz faixas por UF nem a máscara. Não usar para afirmar tamanho ou máscara antes de ler o corpo. |
| `correios-tudo-sobre-cep` | Tudo sobre CEP, Correios (proposto) | 1 | `R/sources-4.md` linha 59 (URL nº 32) | report | Só o título. Id novo, ainda não está em `sources.json`. |
| `correios-busca-cep` | Busca CEP, Correios (proposto) | 1 | `R/sources-4.md` linha 54 (URL nº 27) | report | Consulta interativa de faixas por UF e localidade. Sem lista em massa. Não serve como dado. |
| `correios-manual-api-busca-cep` | Manual API Busca CEP, Correios (proposto) | 1 | `R/deep-research.txt` nota 245 (linhas 2227-2228) | report | Não lido. A Parte E diz que a API oficial usa credenciais contratuais. |
| `correios-edne-basica` | e-DNE Básica, Correios (proposto) | 1 | `R/deep-research.txt` Parte E, tabela (linhas 1547-1570), notas 246 e 247 | unconfirmed | O relatório diz que existe versão Básica gratuita. A afirmação vem de notas secundárias (blog e Reddit), não do site dos Correios. |
| `dr-parte` | Deep research, Parte E | 2 | `R/deep-research.txt` linhas 1389-1400 e 1540-1570; notas 243-249 (linhas 2225-2240) | read | Limites e termos de ViaCEP, BrasilAPI e CepAberto. Não fixa tamanho nem máscara. |
| `viacep` | ViaCEP | 2 | `R/apis.md` seção ViaCEP (linhas 109-116); sonda na linha 29 | read | Sem SLA. Caminho `/ws/{cep}/json/`. Busca com mínimo de 3 caracteres e até 50 resultados (texto da home, lido por agente). Nenhum caso de "não encontrado" foi lido. |
| `brasilapi` | BrasilAPI | 2 | `R/apis.md` seção BrasilAPI (linhas 97-107); sonda na linha 30 | read | Comunitária, em beta. Sem número de limite. O handler v1 devolve 429 a um cliente Go. Sondamos o CEP v2. Não é fonte de regra (D2). |

O que as fontes **não** resolvem: o tamanho e a máscara do CEP (corpo do guia não lido), as faixas por UF (`data.cepRanges`), e qualquer checagem de existência. ViaCEP e BrasilAPI não são fonte de regra (`R/summary.md`, D2). Não citar esses dois para uma regra.

Citações a não reusar: `correios-busca-cep` como base de dados (é consulta interativa); notas 28 e 29 de `sources-4.md` (gist de terceiros e código do handler do BrasilAPI, ambos secundários).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `cep.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (devolve `false`) |
| `cep.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cep.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (só opção inválida) |
| `cep.getAddressInfo` | network (`apis`) | `(cep: string, options?) -> Record \| none` | `provider: "viacep" \| "brasilapi"` (padrão a decidir, ver Pontos em aberto) | `invalid_input`; `network`, `timeout`, `rate_limited`, `upstream` (C-ERR-2) |
| `cep.getInfoByAddress` | network (`apis`) | `(uf: string, city: string, street: string, options?) -> Record[]` | nenhuma | `invalid_argument` (UF); `invalid_input` (cidade ou rua com menos de 3 caracteres); `network`, `timeout`, `rate_limited`, `upstream` |
| `cep.parse` | parse | `(value: string) -> string` | nenhuma | behaviour doc: later phase |
| `cep.getState` | inspect | `(value: string) -> Record` | nenhuma | behaviour doc: later phase (depende de `data.cepRanges`, não lido) |

Operações de rede (C-NET-1): em TS e Dart são assíncronas (`Promise`, `Future`). Em Python, Java, PHP, Go, Ruby e Rust são síncronas. Em C# o nome leva o sufixo `Async` e retorna `Task`. Em Elixir é uma chamada simples. Cada cliente recebe `baseUrl`, `timeout` (10 s), `userAgent` e nenhuma chave (C-NET-2).

## Normalização

Valem C-NORM-1 a C-NORM-8. C-NORM-9 vale para a UF em `getInfoByAddress`.

- Separadores (C-NORM-3): `.`, `-` e espaço ASCII, em qualquer posição e quantidade.
- Alfabeto: dígitos ASCII `0`-`9`. Nenhuma letra (C-NORM-4).
- Tamanho: exatamente 8, depois da normalização (R1, não confirmado). Sem preenchimento: `1310100` não vira `01310100` (C-NORM-7).
- Forma canônica: 8 dígitos, `01310100`.
- Máscara de exibição: `00000-000` (R6, não confirmado).
- Operações de rede mandam a forma canônica no caminho da URL. As sondas de `apis.md` (linhas 29 e 30) usaram `01310100` e tiveram resposta 200.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cep.R1` | Depois da normalização o valor tem exatamente 8 dígitos ASCII. Forma canônica `01310100` | todas | `correios-guia-enderecamento` (corpo não lido); `apis.md` sondas, linhas 29-30 (8 dígitos, 200) | consensus | unconfirmed |
| `cep.R2` | Os separadores são `.`, `-` e espaço ASCII, em qualquer posição e quantidade. Qualquer outro caractere torna o valor inválido | todas | C-NORM-3 | convention | - |
| `cep.R3` | Só dígitos ASCII `0`-`9`. Letras, dígitos de outro alfabeto e largura total são inválidos | todas | C-NORM-4 | convention | - |
| `cep.R4` | Não há checagem de existência offline. Nenhum dígito verificador foi lido. Um valor de 8 dígitos que cumpre R1-R3 pode não existir | isValid, getAddressInfo | `sources-4.md` linha 113 (§5, cep: "Existence check ... no") | consensus | report |
| `cep.R5` | `isValid` devolve `true` se e só se o valor cumpre R1-R3. Nunca lança erro por causa do valor. Checagem de faixa por UF só entra depois que `data.cepRanges` for lido | isValid | C-SIG-1, C-SIG-2, R4 | convention | - |
| `cep.R6` | `format` devolve `00000-000` para um valor que cumpre R1-R3. Outro valor lança `invalid_input`. Não há máscara parcial | format | C-SIG-4. Máscara: nenhuma fonte lida | convention | unconfirmed |
| `cep.R7` | `generate` devolve um valor que cumpre R1-R3, na forma canônica, salvo `formatted: true`. O valor é só para teste: pode ser um CEP em uso (C-SIG-5) | generate | C-SIG-5 | convention | - |
| `cep.R8` | `generate` escolhe o número dentro de uma faixa de UF conhecida. Hoje isso não é garantido, porque `data.cepRanges` não foi lido. Até lá, a única garantia é R7 | generate | catálogo (nota de `cep.generate`); `correios-guia-enderecamento` (faixas não lidas) | consensus | unconfirmed |
| `cep.R9` | `getAddressInfo` normaliza o valor (R1-R3) antes de qualquer chamada de rede. Valor inválido devolve `invalid_input` sem rede | getAddressInfo | C-NORM-1 a C-NORM-8; C-NET-4 | convention | - |
| `cep.R10` | ViaCEP e BrasilAPI são provedores opcionais. Nenhum é fonte de regra. O resultado de um provedor não prova regra nem existência oficial | getAddressInfo, getInfoByAddress | D2 (`summary.md`); `apis.md` seções ViaCEP e BrasilAPI | consensus | read |
| `cep.R11` | Se o provedor não acha um CEP bem formado, `getAddressInfo` devolve `none`. Erro de rede nunca vira `none` | getAddressInfo | C-NULL-1; C-ERR-2 (cita `{"erro": true}` do ViaCEP como exemplo) | convention | unconfirmed |
| `cep.R12` | Erros de rede usam C-ERR-2: `network`, `timeout`, `rate_limited` (429, com `retryAfter` quando vier), `upstream` (5xx ou corpo fora do esquema). `auth` não se aplica, porque nenhum dos dois provedores pede chave. Repetição: no máximo 2 tentativas, só em `network`, `timeout`, 502, 503 e 504, com recuo | getAddressInfo, getInfoByAddress | C-ERR-2; C-NET-3; `apis.md` (sem auth no ViaCEP e no BrasilAPI) | convention | - |
| `cep.R13` | `getInfoByAddress` recebe a UF (C-NORM-9). Cidade e logradouro, depois de `trim`, devem ter pelo menos 3 caracteres. Se não, `invalid_input` | getInfoByAddress | `apis.md` ViaCEP ("minimum 3 characters", texto da home); C-NORM-9 | consensus | read |
| `cep.R14` | `getInfoByAddress` devolve no máximo 50 resultados. Sem resultado, devolve lista vazia, não `none` (C-NULL-2) | getInfoByAddress | `apis.md` ViaCEP ("at most 50 results"); C-NULL-2 | consensus | read |
| `cep.R15` | A biblioteca não varre CEPs. Uso em massa contraria os termos: BrasilAPI proíbe crawling e loops exaustivos; ViaCEP pode bloquear o acesso por tempo indeterminado | getAddressInfo, getInfoByAddress | `deep-research.txt` Parte E, nota 243; `apis.md` ViaCEP (texto da home) | consensus | report |

Sem algoritmo de dígito: não há soma nem mapa de restos para mostrar.

## Casos de borda

- `""` e `"   "`: `isValid` dá `false`. `format` lança `invalid_input` (R1, C-SIG-1).
- `"01310-100"`, `"01310100"`, `" 01310-100 "` e `"01310 100"`: todos normalizam para `01310100` e passam na forma (R2). Convenção.
- `"01310/100"`: `/` não é separador de CEP. Inválido (R2). Convenção.
- `"01310-10a"`: letra. Inválido (R3). Convenção.
- `"０１３１０１００"` (largura total): inválido (R3, C-NORM-4). Convenção.
- `"1310100"` (7 dígitos): inválido (R1). Sem preenchimento (C-NORM-7). Convenção.
- `"013101000"` (9 dígitos): inválido (R1). Convenção.
- Valor com mais de 256 caracteres: `isValid` dá `false`; as outras funções lançam `invalid_input` (C-NORM-8).
- `"00000000"`: cumpre R1-R3, então `isValid` dá `true`. Isso mostra que `isValid` não checa existência (R4, R5). Convenção.
- Zeros à esquerda contam: `"01310100"` e `"1310100"` são valores diferentes (C-NORM-1).
- `getInfoByAddress` com cidade ou rua de 1 ou 2 caracteres: `invalid_input` (R13). Convenção (ver Pontos em aberto, item 9).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `01310-100` | isValid | true | R1-R3, R5 | convention | Forma. O mesmo CEP é a sonda de `apis.md` linha 29 (só o código 200 foi lido) |
| `01310100` | format | `01310-100` | R6 | convention | Máscara não confirmada (R6) |
| `1310100` | isValid | false | R1 | convention | C-NORM-7 |
| `1310100` | format | erro `invalid_input` | R1 | convention | C-SIG-4 |
| `013101000` | isValid | false | R1 | convention | C-NORM-7 |
| `01310.10a` | isValid | false | R3 | convention | C-NORM-4 |
| `０１３１０１００` | isValid | false | R3 | convention | C-NORM-4 |
| `01310/100` | isValid | false | R2 | convention | C-NORM-3 |
| `00000000` | isValid | true | R5 | convention | Mostra o limite: forma válida, existência não checada |
| `generate()` | generate | 8 dígitos; `isValid` true | R7 | model | Propriedade (oráculo) |
| `generate({formatted: true})` | generate | casa com `^\d{5}-\d{3}$`; `isValid` true | R6, R7 | model | Propriedade. Depende de R6 (não confirmado) |
| `getAddressInfo("1310100")` | getAddressInfo | erro `invalid_input`, sem rede | R9 | convention | C-NORM-7 |
| `getInfoByAddress("XX", "Sao Paulo", "Paulista")` | getInfoByAddress | erro `invalid_argument` | R13 | convention | C-NORM-9 |
| `getInfoByAddress("SP", "Sao", "Pa")` | getInfoByAddress | erro `invalid_input` (rua com 2 caracteres) | R13 | convention | Regra de 3 caracteres (`apis.md`) |

Pendentes, sem resultado verificado: `getAddressInfo("01310100")` (resposta do ViaCEP com o endereço) e `getInfoByAddress("SP", "Sao Paulo", "Paulista")` (lista). Nenhum dos dois foi rodado, porque o corpo das respostas não está nos relatórios. Rodar antes de fechar a doc.

## Pontos em aberto

1. **Corpo do Guia de Endereçamento não lido.** R1, R6 e R8 seguem `unconfirmed` até a leitura. Bloqueia o selo `official`. Pietro: decidir se o guia é lido agora.
2. **Máscara `00000-000` (R6) sem fonte.** `cep.format` continua `consensus` no catálogo, porque convenção não rebaixa o selo (C-PROV-1). Pietro: confirmar se aceita isso ou se espera a leitura do guia.
3. **Faixas por UF (`data.cepRanges`, licença desconhecida).** Sem a tabela, `generate` só garante R7 e `isValid` só checa forma. `cep.getState` (fase posterior) depende dela. Pietro: decidir se a tabela entra e de qual fonte (faixas dos Correios ou e-DNE).
4. **Conflito com C-NULL-2 em `getInfoByAddress`.** O pedido de revisão previa `none` sem resultado. A família `network` aceita `none`, mas C-NULL-2 manda lista vazia para lista. A doc segue C-NULL-2 (R14). Pietro: confirmar. Não mudamos a convenção.
5. **`provider` em `getAddressInfo`.** Duas perguntas. (a) Qual é o padrão? Sem fonte. Proposta: `viacep`, que é o endpoint sondado com 200 em `apis.md`. (b) `provider` é opção da operação (C-SIG-7) ou configuração do cliente (C-NET-2)? Proposta: opção da operação. Pietro decide.
6. **Campos de `Record` de `getAddressInfo`.** Nenhum relatório lista os campos da resposta. O v1 do repo tem um tipo com dez campos (`packages/sdks/src/core/via-cep/via-cep.types.ts`). Esse código não é fonte. Fechar a lista com uma resposta real.
7. **Resposta de "não encontrado" do ViaCEP não lida.** C-ERR-2 cita `{"erro": true}`, mas nenhum relatório leu esse corpo nem o código HTTP. O cliente v1 do repo só checa o status HTTP e devolve o JSON, sem olhar `erro`. Testar com um CEP bem formado e sem uso. Até lá, R11 segue `unconfirmed`.
8. **Resposta de bloqueio por uso em massa não lida.** Não sabemos se o ViaCEP responde 429, 403 ou outro código ao bloquear. Isso decide se vira `rate_limited` ou `upstream`.
9. **Mínimo de 3 caracteres: por campo ou só na rua?** O texto da home diz "minimum 3 characters" sem dizer qual campo. R13 aplica aos dois (cidade e logradouro). Pietro: confirmar.
10. **e-DNE Básica.** O relatório diz que existe versão Básica gratuita. A fonte são notas secundárias (246 e 247). A nota 245 diz que a API oficial usa credenciais contratuais. Pietro: decidir se `correios-edne-basica` vai para `sources.json` e com qual status. Hoje fica `unconfirmed`.
11. **Ids novos de fonte** (`correios-tudo-sobre-cep`, `correios-busca-cep`, `correios-manual-api-busca-cep`, `correios-edne-basica`) não estão em `sources.json`. Só os quatro são propostos aqui. Não editei o arquivo.
12. **Fase posterior.** `cep.parse` e `cep.getState` ficam sem regras nesta doc. `cep.getState` depende do item 3.
13. **`cepAberto`** (`apis`, hold para v1.1, token) não entra nesta doc. Ver catálogo.
