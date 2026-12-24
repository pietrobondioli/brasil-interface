# CEP (`cep`)

> Catálogo (gerado, não editar): família `territory` · `cep.format` (official, read), `cep.generate` (consensus, unconfirmed), `cep.getAddressInfo` (consensus, cited), `cep.getInfoByAddress` (consensus, cited), `cep.getState` (consensus, unconfirmed), `cep.isValid` (consensus, cited), `cep.parse` (official, read)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CEP é o código de endereçamento postal dos Correios. Tratamos como 8 dígitos, exibidos como `00000-000`. Lemos o corpo do Guia de Endereçamento e a página Tudo sobre CEP. Os dois dizem que o CEP tem oito algarismos, e o guia mostra o exemplo `01311-000` (R1, R6). O guia não define a máscara em palavras: ela vem só do exemplo.

Não há checagem de existência offline. O CEP não tem dígito verificador próprio. O guia traz um "Validador do CEP Destino", um dígito calculado com os 8 dígitos e impresso na etiqueta. Ele não valida o CEP (R4). Por isso `isValid` só confere a forma (R4, R5).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `correios-guia-enderecamento` | Guia de Endereçamento, Correios | 1 | Definição de CEP; exemplo `01311-000` | read | Corpo lido: "conjunto numérico de oito dígitos" (R1) e o exemplo (R6). Não traz faixas por UF nem máscara em palavras. O "Validador do CEP Destino" é campo da etiqueta, não dígito do CEP (R4). |
| `correios-tudo-sobre-cep` | Tudo sobre CEP, Correios | 1 | Definição de CEP | read | "constituído de oito algarismos" (R1). |
| `correios-busca-cep` | Busca CEP, Correios | 1 | Página de consulta; página Sobre (`veja_tambem/sobre`), aviso de uso | read | A busca de faixas exige CAPTCHA e os resultados não estão arquivados. Aviso da página Sobre (arquivado em `correios-busca-cep-sobre.txt`): "O uso deste aplicativo é restrito a consultas individuais de CEP, destinadas a endereçamentos de objetos de correspondências a serem postadas nos Correios. Para outras finalidades consulte o e-DNE." Não serve como dado. |
| `correios-manual-api-busca-cep` | Manual API Busca CEP, Correios | 1 | Seções 1.2 e 1.3; `GET /v1/ufs` | read | Arquivado. Seção 1.2: a API "tem o escopo exclusivo de consulta aos dados de endereçamento pelos clientes detentores de contratos comerciais". A seção 1.3 exige contrato comercial com o serviço código 86738. `GET /v1/ufs` "Lista todas as UFs e suas respectivas faixas de CEP". O manual não fixa limite de uso para os dados devolvidos. A API não é gratuita. |
| `correios-edne-basica` | e-DNE, Correios (página do produto e tabela de preços) | 1 | Página do produto: "Produto licenciado"; "Informações legais"; tabela de preços | read | Produto licenciado com limites de uso. Básico (R$ 2.950,00) e Master (R$ 6.950,00) são pagos na tabela de preços. O uso gratuito (e-DNE-GU) vale só para endereços próprios da empresa e postagens dos Correios. A página não menciona a tabela de faixas por UF. A afirmação de Básico gratuito no `dr-parte` (notas 246 e 247) não tem apoio (R17). |
| `cep-go-xutils` | go-xutils, `cep_const.go` (MIT) | 2 | Linhas de estado (cidade vazia) | read | Embute o CSV do gist tamnil byte a byte. Não é independente. Só comparação (DEC-151), não é base da tabela. |
| `cep-brazilian-utils` | brazilian-utils, `CEP_RANGES` (MIT) | 2 | `cep-ranges.ts` | read | Baseado no gist tamnil (cabeçalho do arquivo). Não é independente. Só comparação (DEC-151), não é base da tabela. |
| `cep-massa-br` | massa-br, tabela UFS (MIT, gerador de dados de teste) | 2 | `index.js` | read | Omite a segunda faixa de AM, DF e GO; RR termina em 69389999. Só comparação (DEC-151), não é base da tabela. |
| `cep-kennyaires` | faixas-de-cep-cidades-do-brasil (MIT) | 2 | Linhas por cidade | read | Linhas por cidade. Só comparação (DEC-151), não é base da tabela. |
| `cep-tamnil-gist` | gist tamnil, `ceps.csv` | 2 | Origem das listas acima | read | Sem licença declarada. Não incluído. Só comparação (DEC-151), não é base da tabela. |
| `receita-cnpj-estabelecimentos` | Receita Federal, dados abertos do CNPJ: Estabelecimentos (CEP e UF de cada estabelecimento) | 2 | `Estabelecimentos1.zip`, pasta 2026-12, campos 19 e 20 | read | Totais por bloco e UF em `spec/evidence/cep-receita/`. Base da tabela. Licença não confirmada (R17). |
| `cnes-base-dados` | DATASUS, base de dados do CNES (estabelecimentos de saúde) | 2 | `tbEstabelecimento202611.csv`: `CO_CEP`; UF pelos dois primeiros dígitos de `CO_UNIDADE` | read | Segunda fonte. Confirma cada faixa acordada e não contradiz nenhuma. Totais em `spec/evidence/cep-receita/`. Licença não encontrada (R17). |
| `receita-dados-publicos-cnpj` | Receita Federal, página Dados Públicos CNPJ (arquivada) | 2 | Rodapé da página | read | Diz que o conteúdo do site é CC BY-ND 3.0. Não diz a licença dos arquivos de dados. |
| `cep-crosscheck-sites` | Páginas de sites oficiais de tribunais e órgãos de governo, um CEP por UF | 1 | `spec/evidence/cep-lists/crosscheck.json` | cited | Só resultados de busca, não arquivados. DF e RJ usam documentos arquivados (`stf-adi-3940`, `obmep-cpf`). Cada CEP cai na faixa acordada da sua UF (R19). |
| `dr-parte` | Compilação secundária de pesquisa (dez 2026), Parte E, APIs públicas | 2 | Parte E, notas 243-249 | read | Limites e termos de ViaCEP, BrasilAPI e CepAberto. Não fixa tamanho nem máscara. |
| `viacep` | ViaCEP | 2 | Página inicial; respostas gravadas em `spec/domains/cep/fixtures` (2026-12-22) | read | Sem SLA. Caminho `/ws/{cep}/json/`. Busca com mínimo de 3 caracteres e até 50 resultados (texto da home, confirmado pelas sondas). CEP inexistente: 200 com `{"erro": "true"}` (R26). Não é fonte de regra (DEC-53). |
| `brasilapi` | BrasilAPI | 2 | CEP v2, respostas gravadas em `spec/domains/cep/fixtures` (2026-12-22) | read | Comunitária, em beta. Sem número de limite. O 404 mistura "não existe" e "serviço fora" (R27). Não é fonte de regra (DEC-53). |

O que as fontes **não** resolvem: a licença dos dois conjuntos de dados (`data.cepRanges`: R17), as 31 faixas sem UF (R20) e qualquer checagem de existência. Tamanho e máscara estão resolvidos (R1, R6), mas a máscara vem só do exemplo do guia. ViaCEP e BrasilAPI não são fontes de regra (DEC-53). Não os cite para uma regra.

Não reusar: `correios-busca-cep` como base de dados (é consulta interativa), nem o gist de terceiros nem o código do handler do BrasilAPI (ambos secundários). As listas MIT são só comparação, nunca base (DEC-151).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `cep.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (devolve `false`) |
| `cep.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cep.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (só opção inválida) |
| `cep.getAddressInfo` | network (`apis`) | `(cep: string, options?) -> CepAddress \| none` | `provider: "viaCep" \| "brasilApi"` (padrão `viaCep`, R23); opções de cliente (`baseUrl`, `timeout`, `userAgent`) | `invalid_argument` (provider, opções); `invalid_input` (CEP); `network`, `timeout`, `rate_limited`, `upstream`, `not_found` (C-ERR-2) |
| `cep.getInfoByAddress` | network (`apis`) | `(uf: string, city: string, street: string, options?) -> list<CepAddress>` | opções de cliente (`baseUrl`, `timeout`, `userAgent`) | `invalid_argument` (UF, opções); `invalid_input` (cidade ou rua com menos de 3 caracteres); `network`, `timeout`, `rate_limited`, `upstream` |
| `cep.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` (R16) |
| `cep.getState` | inspect | `(value: string) -> Record` (`{ uf }`) | nenhuma | `invalid_input` (forma, R18); `unsupported` (faixa sem UF, R20); `out_of_range` (`00000000` a `00999999`, R21) |

Operações de rede (C-NET-1): em TS e Dart são assíncronas (`Promise`, `Future`). Em Python, Java, PHP, Go, Ruby e Rust são síncronas. Em C# o nome leva o sufixo `Async` e retorna `Task`. Em Elixir é uma chamada simples. Cada cliente recebe `baseUrl`, `timeout` (10 s), `userAgent` e nenhuma chave (C-NET-2).

## Normalização

Valem C-NORM-1 a C-NORM-8. C-NORM-9 vale para a UF em `getInfoByAddress`.

- Separadores (C-NORM-3): `.`, `-` e espaço ASCII, em qualquer posição e quantidade.
- Alfabeto: dígitos ASCII `0`-`9`. Nenhuma letra (C-NORM-4).
- Tamanho: exatamente 8, depois da normalização (R1, confirmado pelo guia). Sem preenchimento: `1310100` não vira `01310100` (C-NORM-7).
- Forma canônica: 8 dígitos, `01310100`.
- Máscara de exibição: `00000-000` (R6, mostrada no exemplo do guia).
- Operações de rede mandam a forma canônica no caminho da URL. As sondas do ViaCEP e do BrasilAPI usaram `01310100` e tiveram resposta 200.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cep.R1` | Depois da normalização o valor tem exatamente 8 dígitos ASCII. Forma canônica `01310100` | todas, parse | `correios-guia-enderecamento` (definição de CEP: "conjunto numérico de oito dígitos"); `correios-tudo-sobre-cep` (definição de CEP: "oito algarismos") | official | read |
| `cep.R2` | Os separadores são `.`, `-` e espaço ASCII, em qualquer posição e quantidade. Qualquer outro caractere torna o valor inválido | todas | C-NORM-3 | convention | - |
| `cep.R3` | Só dígitos ASCII `0`-`9`. Letra ASCII é inválida por esta regra. Dígito de outro alfabeto ou de largura total é símbolo, inválido pela R2 (C-NORM-4) | todas | C-NORM-4 | convention | - |
| `cep.R4` | Não há checagem de existência offline. O CEP não tem dígito verificador próprio. O guia traz um "Validador do CEP Destino" de 1 dígito, calculado com os 8 dígitos, mas ele é campo da etiqueta e não valida o CEP. Um valor de 8 dígitos que cumpre R1-R3 pode não existir | isValid, getAddressInfo | `correios-guia-enderecamento` (corpo lido: "Validador do CEP Destino", campo da linha de dados da etiqueta, não dígito do CEP); nenhuma fonte dá base de CEP em lote (Busca CEP, Lei 6.538/1978) | consensus | cited |
| `cep.R5` | `isValid` devolve `true` se e só se o valor cumpre R1-R3. Nunca lança erro por causa do valor. Não checa as faixas de `data.cepRanges` por UF: quem faz isso é `cep.getState` (R19) | isValid | C-SIG-1, C-SIG-2, R4 | convention | - |
| `cep.R6` | `format` devolve `00000-000` para um valor que cumpre R1-R3. Outro valor lança `invalid_input`. Não há máscara parcial | format | `correios-guia-enderecamento` (exemplo `01311-000`, definição de CEP: a máscara vem do exemplo, o guia não a define em palavras). Erro e "sem máscara parcial": C-SIG-4 (convenção) | official | read |
| `cep.R7` | `generate` devolve um valor que cumpre R1-R3, na forma canônica, salvo `formatted: true`. O valor é só para teste: pode ser um CEP em uso (C-SIG-5) | generate | C-SIG-5 | convention | - |
| `cep.R8` | `generate` escolhe o número dentro de uma faixa de UF conhecida. Isso não é garantido: `generate` não sorteia a partir de `data.cepRanges` (DEC-153). A única garantia é R7 | generate | catálogo (nota de `cep.generate`); `correios-guia-enderecamento` (corpo lido: não traz faixas por UF) | consensus | unconfirmed |
| `cep.R9` | `getAddressInfo` conta primeiro o valor cru: mais de 256 code points, antes do `trim`, devolve `invalid_input` sem rede (C-NORM-8). Depois normaliza o valor (R1-R3). Valor inválido devolve `invalid_input` sem rede | getAddressInfo | C-NORM-1 a C-NORM-8; C-NET-4 | convention | - |
| `cep.R10` | ViaCEP e BrasilAPI são provedores opcionais. Nenhum é fonte de regra. O resultado de um provedor não prova regra nem existência oficial | getAddressInfo, getInfoByAddress | DEC-53; páginas de serviço do ViaCEP e do BrasilAPI | consensus | read |
| `cep.R11` | Se o provedor não acha um CEP bem formado, `getAddressInfo` devolve `none` (R26 para o ViaCEP, R27 para o BrasilAPI). Erro de rede nunca vira `none` | getAddressInfo | C-NULL-1; C-ERR-2 | convention | - |
| `cep.R12` | Erros de rede usam C-ERR-2: `network`, `timeout`, `rate_limited` (429, com `retryAfter` quando vier), `upstream` (5xx; um 400 de qualquer dos provedores, porque o valor já foi conferido antes da chamada (R9); qualquer outro status sem tipo próprio; ou corpo fora do esquema) e `not_found` (404 do provedor, quando a função não devolve `none`). `auth` não se aplica, porque nenhum dos dois provedores pede chave. Repetição: no máximo 2 tentativas, só em `network`, `timeout`, 502, 503 e 504, com recuo | getAddressInfo, getInfoByAddress | C-ERR-2; C-NET-3; ViaCEP e BrasilAPI (sem auth) | convention | - |
| `cep.R13` | `getInfoByAddress` recebe a UF (C-NORM-9). Cidade e logradouro, depois de `trim`, devem ter pelo menos 3 caracteres. Se não, `invalid_input`. A regra vale para os dois campos: as sondas com cidade `Sa` e com rua `Pa` deram 400. Cidade ou rua que não seja texto válido (surrogate isolado, ou bytes que não são UTF-8) também é `invalid_input`, antes de qualquer requisição (C-NORM-1) | getInfoByAddress | C-NORM-9; sondas do ViaCEP (400 com 2 caracteres) | convention | - |
| `cep.R14` | `getInfoByAddress` devolve no máximo 50 resultados: o provedor limita a lista a 50 (a busca de `Paulista` devolveu 50). Sem resultado, devolve lista vazia, não `none` (C-NULL-2) | getInfoByAddress | C-NULL-2; sonda do ViaCEP | convention | - |
| `cep.R15` | A biblioteca não varre CEPs. Uso em massa contraria os termos: BrasilAPI proíbe crawling e loops exaustivos; ViaCEP pode bloquear o acesso por tempo indeterminado | getAddressInfo, getInfoByAddress | `dr-parte`, nota 243; página inicial do ViaCEP | consensus | cited |
| `cep.R16` | `parse` devolve a forma canônica `01310100` para um valor que cumpre R1-R3. Qualquer outro valor gera `invalid_input`. `parse` não acrescenta máscara e não checa existência (R4) | parse | R1-R3; C-NORM-1 a C-NORM-8 | convention | - |
| `cep.R17` | Decisão do dono, DEC-135 (2026-12-22): `cep.getState` vai na 1.0.0. O Pietro aceitou o risco de licença em 2026-12-22 para publicar as faixas como fatos públicos. As faixas vêm de dados abertos da Receita Federal (CNPJ) e do DATASUS (CNES) (DEC-151). Nenhuma licença está confirmada. O rodapé da página da Receita diz: "Todo o conteúdo deste site está publicado sob a licença Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada" (CC BY-ND 3.0, do site). A página dos dados não apareceu, então a licença dos arquivos CNPJ não foi lida. Não foi encontrado texto de licença para o CNES. Os dois são creditados em `NOTICE`. Não é direito consolidado (DEC-135) | getState, data.cepRanges | Decisão do dono (DEC-135), não é regra oficial. Base: `receita-cnpj-estabelecimentos`, `cnes-base-dados`, `receita-dados-publicos-cnpj` | consensus | unconfirmed |
| `cep.R18` | `getState` normaliza o valor (R1-R3). Valor que falha nelas lança `invalid_input` (C-SIG-6) | getState | R1-R3; C-SIG-6 | convention | - |
| `cep.R19` | Um CEP em faixa acordada de `data.cepRanges` (32 faixas para as 27 UFs, DEC-151) devolve o registro `{ uf }` da UF dona da faixa. Só o bloco é conferido: o CEP não precisa estar em uso (R4) | getState | DEC-151; `receita-cnpj-estabelecimentos` (UF dominante de cada bloco: pelo menos 5 linhas e 95%, escolha nossa); `cnes-base-dados` (nenhuma UF contraditória) | consensus | read |
| `cep.R20` | Um CEP em faixa sem UF (31 faixas em `data.cepRanges`: bordas de bloco, fronteiras entre duas UFs, blocos com poucas linhas e os 158 blocos cuja UF muda com o limiar) lança `unsupported`: a tabela não tem UF para ele, de propósito | getState | DEC-151, DEC-152; C-ERR-1 | convention | - |
| `cep.R21` | Um CEP entre `00000000` e `00999999` lança `out_of_range`. A tabela cobre `01000000` a `99999999` sem lacuna | getState | DEC-152; C-ERR-1 | convention | - |
| `cep.R22` | As linhas de `data.cepRanges` cobrem `01000000` a `99999999` sem lacuna nem sobreposição. Cada linha com UF tem uma só UF. As linhas são a saída da derivação do DEC-151. `scripts/test_cep_ranges.py` confere isso, a concordância do CNES e a contagem de 158 blocos | getState, data.cepRanges | DEC-151 | convention | - |
| `cep.R23` | `getAddressInfo` tem a opção `provider`: `viaCep` (padrão) ou `brasilApi`. Outro valor lança `invalid_argument` (campo `provider`) antes de qualquer rede (C-OPT-2). A base padrão depende do provedor: `https://viacep.com.br` para `viaCep` e `https://brasilapi.com.br` para `brasilApi`. Um `baseUrl` dado vale para o provedor escolhido (C-NET-2). | getAddressInfo | C-OPT-2; C-NET-2; DEC-158 | convention | - |
| `cep.R24` | O registro `CepAddress` tem só os campos que os dois provedores dão: `cep` (8 dígitos, sem traço), `uf`, `city` (cidade), `neighborhood` (bairro) e `street` (logradouro). Campo vazio do provedor vira texto vazio. Complemento, código IBGE, DDD e coordenadas ficam de fora (DEC-159). | getAddressInfo, getInfoByAddress | DEC-159; respostas gravadas do ViaCEP e do BrasilAPI | convention | - |
| `cep.R25` | Mapeamento da resposta. ViaCEP: `cep` (`01001-000`, sem o traço), `uf` vai para `uf`, `localidade` vai para `city`, `bairro` vai para `neighborhood` e `logradouro` vai para `street`. BrasilAPI (`/api/cep/v2/{cep}`): `state` vai para `uf`; `cep`, `city`, `neighborhood` e `street` iguais. Corpo sem esses campos, ou `cep` sem 8 dígitos, é `upstream`. | getAddressInfo, getInfoByAddress | respostas gravadas viacep-01001000 e brasilapi-cep-01001000 | convention | - |
| `cep.R26` | Com `provider: viaCep`, um CEP bem formado que o ViaCEP não tem responde 200 com `{"erro": "true"}` (texto, como foi gravado; `true` booleano também conta). `getAddressInfo` devolve `none` (C-NULL-1). Esta é a única forma de não encontrado do ViaCEP que a biblioteca trata. | getAddressInfo | resposta gravada viacep-99999999-inexistente | convention | - |
| `cep.R27` | Com `provider: brasilApi`, uma resposta 404 devolve `none`. O BrasilAPI usa o mesmo 404 quando nenhum serviço acha o CEP e quando um serviço não responde: o corpo lista os erros por serviço e não separa os dois casos. A biblioteca não separa, então este caso é limitação do provedor (DEC-160). Para uma resposta exata, use `viaCep`. | getAddressInfo | resposta gravada brasilapi-cep-inexistente (404, service_error); DEC-160 | convention | - |
| `cep.R28` | `getInfoByAddress` faz GET em `{baseUrl}/ws/{UF}/{cidade}/{logradouro}/json/`, com a UF em maiúsculas e cidade e logradouro codificados em UTF-8 (percent-encoding). A resposta é uma lista de até 50 itens (R14), e cada item vira `CepAddress` (R24, R25). A lista sai na ordem do ViaCEP, sem reordenar. Lista vazia é lista vazia. | getInfoByAddress | respostas gravadas viacep-busca-sp-sao-paulo-paulista (50 itens) e viacep-busca-vazia | convention | - |

Sem algoritmo de dígito: não há soma nem mapa de restos para mostrar.

## Casos de borda

- `""` e `"   "`: `isValid` dá `false`. `format` lança `invalid_input` (R1, C-SIG-1).
- `"01310-100"`, `"01310100"`, `" 01310-100 "` e `"01310 100"`: todos normalizam para `01310100` e passam na forma (R2). Convenção.
- `"01310/100"`: `/` não é separador de CEP. Inválido (R2). Convenção.
- `"01310-10a"`: letra. Inválido (R3). Convenção.
- `"０１３１０１００"` (largura total): inválido (R3, C-NORM-4). Convenção.
- `"1310100"` (7 dígitos): inválido (R1). Sem preenchimento (C-NORM-7). Convenção.
- `"013101000"` (9 dígitos): inválido (R1). Convenção.
- Valor com mais de 256 code points, contados antes do `trim`: `isValid` dá `false`; as outras funções lançam `invalid_input` (C-NORM-8).
- `"00000000"`: cumpre R1-R3, então `isValid` dá `true`. Isso mostra que `isValid` não checa existência (R4, R5). Convenção.
- Zeros à esquerda contam: `"01310100"` e `"1310100"` são valores diferentes (C-NORM-1).
- `getInfoByAddress` com cidade ou rua de 1 ou 2 caracteres: `invalid_input` (R13). Convenção (ver Pontos em aberto, item 9).
- `getAddressInfo("99999999")` com ViaCEP: `none` (R26). Com BrasilAPI: `none` pelo 404, com a limitação de R27.
- `"01311-000"` (SP): `getState` devolve `{ uf: "SP" }` (R19).
- `"69300-000"` (bloco entre AM e RR, sem UF): `getState` lança `unsupported` (R20).
- `"00500-000"` (sem bloco): `getState` lança `out_of_range` (R21).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `"01311-000"` | getState | `{ uf: "SP" }` | R19 | secondary | `correios-guia-enderecamento` (exemplo `01311-000`) |
| `"69300-000"` | getState | erro `unsupported` | R20 | convention | DEC-151 |
| `"78900-000"` | getState | `{ uf: "RO" }` | R19 | consensus | `receita-cnpj-estabelecimentos`, `cnes-base-dados` |
| `"1310100"` | getState | erro `invalid_input` | R18 | convention | C-SIG-6 |
| `01311-000` | isValid | true | R1, R2, R5 | official | Exemplo impresso no Guia de Endereçamento |
| `01310-100` | isValid | true | R1-R3, R5 | convention | Forma. O mesmo CEP é a sonda do ViaCEP (só o código 200 foi lido) |
| `01310100` | format | `01310-100` | R6 | convention | Máscara do exemplo do guia (R6) |
| `1310100` | isValid | false | R1 | convention | C-NORM-7 |
| `1310100` | format | erro `invalid_input` | R1 | convention | C-SIG-4 |
| `013101000` | isValid | false | R1 | convention | C-NORM-7 |
| `01310.10a` | isValid | false | R3 | convention | C-NORM-4 |
| `０１３１０１００` | isValid | false | R3 | convention | C-NORM-4 |
| `01310/100` | isValid | false | R2 | convention | C-NORM-3 |
| `00000000` | isValid | true | R5 | convention | Mostra o limite: forma válida, existência não checada |
| `generate()` | generate | 8 dígitos; `isValid` true | R7 | model | Propriedade (oráculo) |
| `generate({formatted: true})` | generate | casa com `^\d{5}-\d{3}$`; `isValid` true | R6, R7 | model | Propriedade. Depende de R6 (máscara do exemplo do guia) |
| `getAddressInfo("1310100")` | getAddressInfo | erro `invalid_input`, sem rede | R9 | convention | C-NORM-7 |
| `getInfoByAddress("XX", "Sao Paulo", "Paulista")` | getInfoByAddress | erro `invalid_argument` | R13 | convention | C-NORM-9 |
| `getInfoByAddress("SP", "Sao", "Pa")` | getInfoByAddress | erro `invalid_input` (rua com 2 caracteres) | R13 | convention | Regra de 3 caracteres (página inicial do ViaCEP) |
| `01310-100` | parse | `01310100` | R2, R16 | convention | Forma canônica |
| `01310/100` | parse | erro `invalid_input` | R2, R16 | convention | C-NORM-3 |
| `1310100` | parse | erro `invalid_input` | R1, R16 | convention | C-NORM-7 |

Os resultados desta tabela vêm das respostas gravadas em `spec/domains/cep/fixtures` (2026-12-22), não de testes contra a rede. Os casos de `getAddressInfo` e `getInfoByAddress` estão em `spec/domains/cep/contract.json`.

## Pontos em aberto

1. **Corpo do Guia de Endereçamento lido (resolvido).** R1 e R6 passam a `official`, com status `read`: o guia dá oito dígitos e o exemplo `01311-000`. O corpo não traz faixas por UF, então R8 segue `unconfirmed`.
2. **Máscara `00000-000` (R6): resolvida pelo exemplo.** O guia mostra `01311-000` e não define a máscara em palavras. A regra de erro e a ausência de máscara parcial são C-SIG-4 (convenção, que não rebaixa o selo, C-PROV-1). Nada em aberto.
3. **Faixas por UF (`data.cepRanges`): a partir de dados abertos (Receita CNPJ e DATASUS CNES).** Um bloco são os cinco primeiros dígitos do CEP. Uma UF é dona de um bloco quando tem pelo menos 5 linhas e pelo menos 95% delas (escolha nossa). Isso dá 32 faixas acordadas para as 27 UFs. AM, DF e RO têm duas faixas cada. GO tem três: duas, e uma terceira que cobre um bloco (72982, acordada só pelo CNES). 31 faixas ficam sem suporte (R20). Estabilidade: com 3 linhas, 27 blocos mudam de UF; com 10 linhas, 131 blocos mudam. Esses 158 blocos ficam sem suporte, a menos que o CNES acorde sozinho, e só o 72982 passa. O CNES concorda com todas as faixas acordadas. As listas MIT são só comparação, e nenhuma é mantida no repo. Pela regra em `cep-lists/README.md` (um bloco fica coberto quando os seus 1.000 CEPs cabem dentro de uma faixa da lista): brazilian-utils cobre 98.900 blocos, 98.231 concordam, 0 discordam; massa-br cobre 98.390, 97.331 concordam, 403 discordam (GO onde a tabela diz DF: as linhas da Receita e do CNES nos blocos 73001 a 73403 são todas DF); kennyaires cobre 95.626, 95.032 concordam, 0 discordam. Em aberto: a licença (R17), e uma fonte para as 31 faixas sem suporte. Totais e método: `spec/evidence/cep-receita/README.md`.
4. **Conflito com C-NULL-2 em `getInfoByAddress`.** Uma proposta anterior previa `none` sem resultado. A família `network` aceita `none`, mas C-NULL-2 manda lista vazia para lista. A doc segue C-NULL-2 (R14). Em aberto: confirmar esta leitura. Não mudamos a convenção.
5. **`provider` em `getAddressInfo`. Resolvido (DEC-158).** Padrão `viaCep`. `provider` é opção da operação (C-SIG-7), e a base de cada provedor é o padrão dele (R23).
6. **Campos de `CepAddress`. Resolvido (DEC-159).** Os campos são os que os dois provedores dão (R24), lidos das respostas gravadas. O tipo do v1 do repo não é fonte.
7. **Resposta de "não encontrado" do ViaCEP. Resolvido (R26).** Para um CEP bem formado e sem uso, o ViaCEP responde 200 com `{"erro": "true"}` (texto). O C-ERR-2 cita a mesma resposta com booleano.
8. **Resposta de bloqueio por uso em massa não lida.** Em aberto: o ViaCEP responde 429, 403 ou outro código ao bloquear? Isso decide se vira `rate_limited` ou `upstream`.
9. **Mínimo de 3 caracteres. Resolvido (R13).** As sondas com cidade `Sa` e com rua `Pa` deram 400. O mínimo vale para os dois campos.
10. **e-DNE e a afirmação de Básico gratuito (resolvido).** A página do produto (`correios-edne-basica`, lida) lista a base Básica como paga (R$ 2.950,00) e diz que o e-DNE é licenciado com limites de uso. Ela não menciona a tabela de faixas por UF. A afirmação de Básico gratuito no `dr-parte` (notas 246 e 247) não tem apoio nessa página. A API Manual (`correios-manual-api-busca-cep`, lida) exige contrato comercial (seção 1.3). A R17 registra isso.
11. **`cep.parse` escrito (R16). `cep.getState` escrito (R18 a R22).** A tabela é `data.cepRanges` (DEC-151).
13. **`cepAberto`** (`apis`, hold para v1.1, token) não entra nesta doc. Ver catálogo.
14. **"Validador do CEP Destino" (R4).** O corpo do guia define um validador de 1 dígito, calculado com os 8 dígitos do CEP, para a linha de dados da etiqueta. Lido como campo da etiqueta, e não como dígito do CEP, `isValid` segue só na forma. Em aberto: confirmar essa leitura. Se o validador entrar em `isValid`, R4 e R5 mudam.
15. **Separador `.` (R2).** O guia diz que os algarismos do CEP "não deverão ser sublinhados ou separados por ponto" (ao escrever). R2 ainda aceita `.` na entrada (C-NORM-3). Em aberto: manter `.` como separador de entrada, ou tirá-lo da lista do CEP?
