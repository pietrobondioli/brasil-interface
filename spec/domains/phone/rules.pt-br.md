# Telefone (`phone`)

> Catálogo (gerado, não editar): família `contact` · `phone.format` (consensus, cited, ainda sem contrato), `phone.generate` (consensus, cited, ainda sem contrato), `phone.isValid` (consensus, cited, ainda sem contrato), `phone.isValidLandline` (pendente), `phone.isValidMobile` (pendente), `phone.isValidService` (pendente), `phone.parse` (pendente), `phone.removeInternationalDialingCode` (consensus, cited, ainda sem contrato)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O número de telefone brasileiro, pelo plano de numeração da ANATEL. Um número nacional tem um código de área (DDD) de 2 dígitos, seguido do número do assinante: 8 dígitos para fixo (começa com 2 a 5) ou 9 dígitos para móvel (começa com 9). Número de telefone não tem dígito verificador, então `isValid` confere só o plano de numeração. Números de serviço (códigos de utilidade pública e CNG, arts. 27-28 da Res. 749/2022) são outra classe e não são aceitos por `isValid`.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `anatel-res-749-2022` | Resolução Anatel 749, de 15/03/2022 (Regulamento de Numeração) | 1 | arts. 27-28 (utilidade pública, CNG) | cited | O site da Anatel não respondeu (HTTP 520) quando tentamos, em 20/12/2026. Texto não lido. O `dr-a11` cita a este ato os artigos de CNG e utilidade pública, e cita as regras de dígitos de fixo e móvel e a data de 06/11/2016 a um site secundário, não ao ato. |
| `anatel-res-777-2025` | Resolução Anatel 777, de 28/04/2025 (RGST) | 1 | DOU 30/04/2025 | cited | O `dr-a11` diz que ela alterou os arts. 11, 12 e 21 da Res. 749. Não lemos e não sabemos se esses artigos tocam as regras abaixo. |
| `dr-a11` | Compilação secundária de pesquisa (dez. 2026), seção A11 (Telefones e 67 DDDs) | 2 | seção A11 | read | Fonte da tabela de DDDs, das regras de dígitos e da estrutura de CNG e utilidade pública. Nossa conferência: os 67 códigos da tabela são internamente consistentes (27 UFs, total 67, igual a 11 a 99 menos os 8 códigos que terminam em 0 menos as 14 exclusões listadas). Isso confere a compilação, não a Anatel. |
| `anatel-pgcn` | Anatel `pgcn.zip` (município para CN) | 1 | coluna `CN` (DDD) | read (só cabeçalho) | Cabeçalho conferido. Dados não lidos. Pode confirmar a lista de 67 DDDs quando os dados forem lidos. |
| `dr-a15` | Compilação secundária de pesquisa (dez. 2026), seção A15 (Pix), chave de telefone E.164 | 2 | forma E.164 | read | Fonte da forma E.164 `+55`. O padrão de chave Pix que ela imprime é de chave Pix, não desta função. |
| `anatel-res-755-2022` | Resolução Anatel 755/2022 | 1 | (nenhuma) | cited | Citada no `dr-a11` e na DEC-60. Texto não lido. Revogou o anexo fixo do PGCN a partir de 31/12/2022 (segundo o `dr-a11`). Nenhuma regra abaixo depende dela. |
| `anatel-res-794-2026` | Resolução Anatel 794, de 06/11/2026 | 1 | (nenhuma) | cited | Citada no `dr-a11` e na DEC-60. Texto não lido. O `dr-a11` diz que ela muda só usuários visitantes. Nenhuma regra abaixo depende dela. |

O que as fontes **não** resolvem: o texto da Res. 749 (o ato em si, não a compilação), se os 67 códigos são a lista da Anatel ou uma cópia secundária, e a lista de códigos de utilidade pública de 3 dígitos válidos (o art. 27 dá só a estrutura).

Citações erradas ou sem apoio, não readicionar:

- Res. Anatel 553/2010 e "DDD 11 desde julho de 2012" não são fontes. O `dr-a11` diz que a 553/2010 não estava nos textos que leu, então as duas se apoiam só em memória.
- A expressão "030311 prefix obligation revoked" está errada. O `dr-a11` diz `0303`. Usar `0303`.
- A revogação da obrigação do `0303` para telemarketing se apoia em um vídeo do YouTube citado no `dr-a11`. Fraca. Nenhuma regra a usa.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `phone.isValid` | predicate | `(value: string) -> bool` | nenhuma (ver R8: o DDD é sempre checado) | nenhum (retorna `false`) |
| `phone.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `phone.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (só opção ruim) |
| `phone.removeInternationalDialingCode` | convert | `(value: string) -> string` | nenhuma | `invalid_input` |
| `phone.isValidLandline` | predicate (sem doc de comportamento ainda) · **pendente** | `(value: string) -> bool` | nenhuma | nenhum |
| `phone.isValidMobile` | predicate (sem doc de comportamento ainda) · **pendente** | `(value: string) -> bool` | nenhuma | nenhum |
| `phone.isValidService` | predicate (sem doc de comportamento ainda) · **pendente** | `(value: string) -> bool` | nenhuma | nenhum |
| `phone.parse` | parse (sem doc de comportamento ainda) · **pendente** | `(value: string) -> string` | nenhuma | `invalid_input` |

As linhas sem doc de comportamento ainda estão aqui para o conjunto ficar completo. R6 e R7 dizem as regras que elas precisam.

## Normalização

- C-NORM-1, C-NORM-4, C-NORM-7 e C-NORM-8 valem. C-NORM-2 (trim) vale antes de tudo.
- Separadores (C-NORM-3, convenção, DEC-11): `(`, `)`, `-` e espaço ASCII, em qualquer posição, quantas vezes for. `+` nunca é separador (C-NORM-3, DEC-32); um `+55` inicial é tratado pela R9.
- Alfabeto: dígitos ASCII `0`-`9` só. Sem letras.
- Tamanho depois da normalização: 10 dígitos (fixo) ou 11 dígitos (móvel). Sem preenchimento.
- Forma canônica (C-NORM-6): DDD seguido do número do assinante, só dígitos. `1133333333` (fixo), `11999999999` (móvel).
- Máscara de exibição (convenção): `DD NNNN-NNNN` para fixo, `DD NNNNN-NNNN` para móvel. O `dr-a11` mostra `11 3333-3333` e `11 99999-9999` como exemplos. A forma com parênteses `(11) 99999-9999` não está em nenhuma fonte que temos.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `phone.R1` | Depois da normalização, o valor tem 10 dígitos (fixo) ou 11 dígitos (móvel): um DDD de 2 dígitos e um número de assinante. Qualquer outro tamanho é inválido | todos | `dr-a11` (8 e 9 dígitos depois do DDD), C-NORM-7 | consensus | cited |
| `phone.R2` | Separadores são `(`, `)`, `-` e espaço, em qualquer posição, quantas vezes for. O `+` não é separador: só é aceito como o `+55` inicial removido pela R9. Qualquer outro `+` torna o valor inválido para `isValid`, `format` e `parse` | todos | C-NORM-3 (ver Ponto em aberto 2) | convention | n/a |
| `phone.R3` | O DDD (os 2 primeiros dígitos da forma canônica) tem de ser um dos 67 códigos da tabela abaixo | isValid | `dr-a11`, `anatel-res-749-2022` | consensus | cited |
| `phone.R4` | Assinante móvel: 9 dígitos, primeiro dígito `9`. A forma móvel vale em todo o país desde 06/11/2016 | isValid, format, generate | `dr-a11` (data citada a um site secundário) | consensus | cited |
| `phone.R5` | Assinante fixo: 8 dígitos, primeiro dígito `2`, `3`, `4` ou `5` | isValid, format | `dr-a11` | consensus | cited |
| `phone.R6` | `isValid` é verdadeiro quando valem R1, R2 e R3 e o número do assinante cumpre R4 (9 dígitos) ou R5 (8 dígitos). Um valor de 10 dígitos com assinante no formato móvel, ou de 11 dígitos com assinante no formato fixo, é inválido. `isValid` não aceita números de serviço | isValid | R1-R5; exclusão de serviço é convenção | convention | n/a |
| `phone.R7` | Números de serviço (sem doc de comportamento ainda, `isValidService`): CNG tem 11 dígitos, começa com `0` e cobre os prefixos `0300`, `0303`, `0500`, `0800` e `0900`. Códigos de utilidade pública têm 3 dígitos, com possíveis dígitos de extensão. A lista de códigos de utilidade válidos não está na compilação | isValidService (sem doc de comportamento ainda) | `anatel-res-749-2022` arts. 27-28, via `dr-a11` | consensus | cited (lista de códigos de utilidade: não confirmado) |
| `phone.R8` | A checagem de DDD é sempre ligada (DEC-18). `phone.isValid` não recebe `mode`. O modo estrito/permissivo da DEC-65 vale só para chaves Pix (`pixKey`) | isValid | DEC-18; DEC-65 | convention | n/a |
| `phone.R9` | `removeInternationalDialingCode`: depois do trim, um `+55` inicial é removido e o resto do valor volta sem mudança (separadores mantidos). Um `55` sem `+` não é removido. Valor sem prefixo `+55` volta sem mudança. Se não sobrar nada depois da remoção, lança `invalid_input` | removeInternationalDialingCode | forma `+55`: `dr-a15` (forma E.164). `55` sem `+` não é removido: DDD 55 está na tabela (RS) | convention | cited (só a forma `+55`) |
| `phone.R10` | `format` confere R1 e a regra do assinante (R4 ou R5). Não confere R3 (C-SIG-2: só forma). Devolve `DD NNNN-NNNN` (fixo) ou `DD NNNNN-NNNN` (móvel) | format | C-SIG-2; máscara dos exemplos de `dr-a11` | convention | cited (exemplos) |
| `phone.R11` | `parse` devolve a forma canônica (C-NORM-6) de um valor que passa as checagens de forma da R10. Não confere R3 | parse (sem doc de comportamento ainda) | C-SIG-2, C-NORM-6 | convention | n/a |
| `phone.R12` | `generate` devolve um número móvel válido: DDD escolhido entre os 67 códigos, assinante com 9 dígitos começando por `9`. Sai na forma canônica, a menos que `formatted: true`. Só dados de teste: um número gerado pode pertencer a uma pessoa real | generate | C-SIG-5, C-MODE-3 | convention | n/a |

### Os 67 DDDs

Fonte: `dr-a11` (status cited: a tabela vem de uma compilação secundária). As 27 UFs somam 67 códigos.

| UF | DDDs | Notas do `dr-a11` |
|---|---|---|
| SP | 11, 12, 13, 14, 15, 16, 17, 18, 19 | |
| RJ | 21, 22, 24 | |
| ES | 27, 28 | |
| MG | 31, 32, 33, 34, 35, 37, 38 | |
| PR | 41, 42, 43, 44, 45, 46 | 42 inclui Porto União (SC). Alguns municípios do PR usam 47 ou 49 |
| SC | 47, 48, 49 | 47 inclui Rio Negro (PR). Porto União (SC) usa 42 |
| RS | 51, 53, 54, 55 | |
| DF | 61 | 61 cobre também 12 municípios do Entorno de GO |
| GO | 62, 64 | 12 municípios de GO usam 61 |
| MT | 65, 66 | |
| MS | 67 | 67 cobre os 79 municípios de MS (fonte secundária, via `dr-a11`) |
| TO | 63 | |
| AC | 68 | |
| RO | 69 | |
| PA | 91, 93, 94 | |
| AM | 92, 97 | |
| RR | 95 | |
| AP | 96 | |
| BA | 71, 73, 74, 75, 77 | |
| SE | 79 | |
| PE | 81, 87 | |
| AL | 82 | |
| PB | 83 | |
| RN | 84 | |
| CE | 85, 88 | |
| PI | 86, 89 | |
| MA | 98, 99 | |

Exclusões (`dr-a11`): os candidatos são 11 a 99 (89 códigos). Ficam de fora todo código que termina em 0 (20, 30, 40, 50, 60, 70, 80, 90) e os 14 códigos 23, 25, 26, 29, 36, 39, 52, 56, 57, 58, 59, 72, 76, 78. 89 - 8 - 14 = 67. Códigos fora de 11 a 99 (por exemplo `10`) não são DDDs.

## Casos de borda

- `""` e `"   "`: `isValid` falso; `format` e `parse` lançam `invalid_input`. Regra: C-SIG-1 e R1. Convenção.
- `"11 3333-3333"`, `"11-99999-9999"`, `"(11) 99999-9999"`: todos válidos. Separadores em qualquer posição (R2). Convenção.
- `"11/3333-3333"`, `"11.3333.3333"`: `/` e `.` não são separadores, então são inválidos (C-NORM-3, DEC-11). Convenção.
- `"+55 11 99999-9999"`: `isValid` falso, porque `+` não é separador (R2). Com `removeInternationalDialingCode` antes e depois `isValid`, dá verdadeiro. Convenção, ver Ponto em aberto 2.
- `"+1 (2)99999-9999"`: `isValid` falso pela R2. Se `+` fosse removido como separador, os dígitos `12999999999` seriam lidos como DDD 12 mais um móvel e dariam verdadeiro. Esse é o motivo da R2 e de `+` nunca ser separador.
- `"55 3333-3333"`: válido (DDD 55 está na lista do RS). `removeInternationalDialingCode` devolve sem mudança (R9).
- `"011 99999-9999"`: inválido (12 dígitos). O zero de tronco não é tratado (Ponto em aberto 4).
- `"1133333"` (curto demais), `"1199999999999"` (longo demais): inválidos (R1). Sem preenchimento, sem corte.
- `"1199999999"`: 10 dígitos, assinante começa com `9`, então não é fixo nem móvel. Inválido (R6).
- `"11 9999-9999"`: assinante de 8 dígitos começando com `9`. Inválido (R5).
- `"11 1333-3333"`: assinante fixo começando com `1`. Inválido (R5).
- `"10 99999-9999"` e `"10998765432"`: o DDD `10` não está na tabela. Inválido (R3).
- `"11999999999"` (nove 9) e `"11 22222222"` (oito 2): válidos. Nenhuma fonte rejeita dígitos repetidos. Convenção: não criamos essa regra.
- Letras (`"11 3333-333A"`), dígitos de largura total ou indo-arábicos (`"１１ ９９９９９-９９９９"`): inválidos (C-NORM-4).
- `0` antes do DDD (`"0 11 ..."`): inválido (R1). Códigos de tronco estão fora do escopo.
- Valor com mais de 256 caracteres: `isValid` falso sem mais nada (C-NORM-8).
- Sem mapa de resto: número de telefone não tem dígito verificador, então não há ramo de resto a cobrir.
- Um número que passa todas as regras pode ainda não estar atribuído ou estar inativo. `isValid` não verifica isso (nenhuma fonte dá uma consulta ao vivo). Convenção.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `11 3333-3333` | isValid | true | R1, R3, R5 | secondary | exemplo do `dr-a11` (fixo) |
| `11 99999-9999` | isValid | true | R1, R3, R4 | secondary | exemplo do `dr-a11` (móvel) |
| `(11) 99999-9999` | isValid | true | R1, R2, R3, R4 | derived | calculado a partir de R1-R4 |
| `12 99999-9999` | isValid | true | R3, R4 | derived | DDD 12 está na lista de SP |
| `55 3333-3333` | isValid | true | R3, R5 | derived | DDD 55 está na lista do RS |
| `11 1333-3333` | isValid | false | R5 | derived | assinante fixo começa com 1 |
| `11 9999-9999` | isValid | false | R5 | derived | assinante de 8 dígitos começa com 9 |
| `1199999999` | isValid | false | R6 | derived | 10 dígitos, nenhum formato |
| `10 99999-9999` | isValid | false | R3 | derived | DDD 10 não está na tabela |
| `+5510998765432` | isValid | false | R2 | derived | número é o valor de teste do br-validators citado no `dr-a11`. Resultado derivado |
| `10998765432` | isValid | false | R3 | derived | mesmo número, sem `+55` |
| `+55 11 99999-9999` | removeInternationalDialingCode | `11 99999-9999` | R9 | convention | forma `+55`: `dr-a15` (forma E.164) |
| `55 3333-3333` | removeInternationalDialingCode | `55 3333-3333` | R9 | convention | `55` sem `+` não é removido (DDD 55) |
| `+55 11 99999-9999` | isValid | false | R2 | convention | Ponto em aberto 2 |
| `+1 (2)99999-9999` | isValid | false | R2 | convention | Ponto em aberto 2 |
| `1133333333` | format | `11 3333-3333` | R10 | convention | máscara do exemplo do `dr-a11` |
| `11999999999` | format | `11 99999-9999` | R10 | convention | máscara do exemplo do `dr-a11` |
| `1199999999` | format | erro `invalid_input` | R10 | derived | 10 dígitos começando com 9 |
| `11 3333-3333` | parse | `1133333333` | R11 | convention | C-NORM-6 |
| `(11) 99999-9999` | parse | `11999999999` | R11 | convention | C-NORM-6 |
| `""` | isValid | false | R1 | convention | C-SIG-1 |
| `011 99999-9999` | isValid | false | R1 | derived | 12 dígitos |
| `generate()` | generate | 11 dígitos, móvel, `isValid` true | R12 | model | propriedade (oráculo) |
| `{formatted: true}` | generate | casa com `^\d{2} \d{5}-\d{4}$` e `isValid` true | R12 | model | propriedade |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` funciona, `parse(format(parse(x))) == parse(x)`, e `isValid(x) == isValid(format(parse(x)))`. `isValid(generate()) == true` para todo sorteio.

## Pontos em aberto

1. **Checagem de DDD fixa (DEC-18).** `phone.isValid` sempre checa o DDD. O modo estrito/permissivo vale só para chaves Pix de telefone (DEC-65).
2. **`+` não é separador (DEC-32).** `+` só é aceito como `+55` inicial (R9), então `+1 (2)99999-9999` é inválido.
3. **`55` sem `+`.** A R9 não remove um `55` sem `+`, porque o DDD 55 (RS) existe. Em aberto: confirmar.
4. **Zero de tronco e códigos de operadora.** A discagem de longa distância (`0` mais código de operadora mais DDD) não está em nenhuma fonte que temos. Esses valores são inválidos hoje. Em aberto: a v1 precisa disso? Se precisar, falta uma fonte.
5. **Escopo do `isValid`.** A R6 faz `isValid` = fixo ou móvel, e rejeita números de serviço. Isso é convenção. Em aberto: confirmar esse escopo.
6. **Máscara de exibição.** A R10 usa a forma com espaço dos exemplos do `dr-a11`. A forma com parênteses `(11) 99999-9999` é comum, mas nenhuma fonte que temos a imprime. Em aberto: qual máscara o `format` deve usar? Até lá, a máscara é convenção.
7. **Anatel não lida.** `anatel-res-749-2022` está em `cited`, vindo do `dr-a11`. A tabela de DDDs e a data de 06/11/2016 são citadas a sites secundários. Opções: ler a Res. 749 de um espelho legível da Anatel, ou conferir os 67 códigos com a coluna `CN` do `pgcn.zip`, depois de ler os dados. Até lá, o rótulo `official` do cabeçalho se apoia no `dr-a11`. Em aberto: manter o rótulo `official`, ou baixar para `consensus`? O rótulo vem do catálogo.
8. **Códigos de utilidade.** A R7 dá a estrutura (3 dígitos, possíveis extensões), mas não a lista de códigos válidos. Em aberto: quais códigos de utilidade são válidos? Precisa existir antes de `isValidService` ter doc.
9. **Res. 777/2025 e 794/2026.** O `dr-a11` diz que a 777 altera os arts. 11, 12 e 21 da Res. 749. Não checamos se esses artigos tocam as R1-R5. Em aberto: tocam? Checar antes de este doc ficar definitivo.
10. **Registros de fonte.** `sources.json` deveria registrar que a data de 06/11/2016 do `anatel-res-749-2022` é citada a um site secundário. Em aberto: o catálogo deve ser atualizado para dizer isso?
11. **Tipo do generate.** A R12 gera só números móveis. Em aberto: `generate` também deve devolver fixos?
12. **Chaves de telefone Pix (fora desta função).** O padrão da compilação para chaves de telefone Pix (`^\+55[1-9]{2}9\d{8}$`, `dr-a15` forma E.164) aceita só números móveis. Em aberto: como o doc da `pixKey` deve tratar isso, incluindo o modo da DEC-65?
13. **Números ativos.** `isValid` não verifica se o número está atribuído ou ativo. Nenhuma fonte dá uma consulta, e nenhuma está prevista.
