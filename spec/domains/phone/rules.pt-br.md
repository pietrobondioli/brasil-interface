# Telefone (`phone`)

> Catálogo (gerado, não editar): família `contact` · `phone.format` (consensus, cited), `phone.generate` (consensus, cited), `phone.isValid` (consensus, cited), `phone.isValidLandline` (consensus, cited), `phone.isValidMobile` (consensus, cited), `phone.isValidService` (consensus, unconfirmed), `phone.parse` (consensus, cited), `phone.removeInternationalDialingCode` (consensus, cited)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O número de telefone brasileiro, pelo plano de numeração da ANATEL. Um número nacional tem um código de área (DDD) de 2 dígitos, seguido do número do assinante. Hoje (Res. Anatel 749/2022, arts. 11 I a e 12 I a): 8 dígitos para fixo/STFC e SCM (começa com `2` a `6`) ou 9 dígitos para móvel/SMP (começa com `7`, `8` ou `9`). A partir de 01/03/2027 (Res. Anatel 777/2025, arts. 21-22, Acórdão 202/2025): 8 dígitos para fixo/STFC (começa com `2` a `5`) ou 9 dígitos para móvel/SMP (começa com `8` ou `9`, com `6` destinado ao SCM). Número de telefone não tem dígito verificador, então `isValid` confere só o plano de numeração. Números de serviço (códigos de utilidade pública de 3 dígitos, arts. 9 II e 13-14, e CNG de 10 dígitos — 11 com o `0` nacional, arts. 18 e 28 da Res. 749/2022) são outra classe e não são aceitos por `isValid`.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `anatel-res-749-2022` | Resolução Anatel 749, de 15/03/2022 (Regulamento de Numeração) | 1 | arts. 9 II, 11, 12, 13-14, 18, 28 | read | Texto lido em 21/12/2026 (`spec/evidence`). Art. 11 I a): fixo `2` a `6` (STFC/SCM). Art. 12 I a): móvel `7`, `8` e `9` (SMP; `700` SMGS). Art. 18 e 28: CNG (`300`, `303`, `500`, `800`, `900`, 10 dígitos; 11 com `0` nacional). Art. 9 II e arts. 13-14: SUP de 3 dígitos. Não contém lista de DDDs nem a data de 06/11/2016. O art. 11 II (`"57"`) foi revogado pela Res. 768/2024. |
| `anatel-res-777-2025` | Resolução Anatel 777, de 28/04/2025 (RGST) | 1 | arts. 21-23 | read | Texto lido em 21/12/2026 (`spec/evidence`). Os arts. 21-23 alteram os arts. 11, 12 e 21 da Res. 749, com vigência em **01/03/2027** (Acórdão 202/2025): fixo `2` a `5` (STFC), móvel `8` e `9` (SMP) e `6` (SCM), além de `700` (SMGS/SMP por satélite). |
| `dr-a11` | Compilação secundária de pesquisa (dez. 2026), seção A11 (Telefones e 67 DDDs) | 2 | seção A11 | read | Fonte da tabela de DDDs e da data de 06/11/2016 (citada a site secundário). Nossa conferência: os 67 códigos da tabela são internamente consistentes (27 UFs, total 67, igual a 11 a 99 menos os 8 códigos que terminam em 0 menos as 14 exclusões listadas). Isso confere a compilação, não a Anatel. |
| `anatel-pgcn` | Anatel `pgcn.zip` (município para CN) | 1 | coluna `CN` (DDD) | read | Lido por inteiro em 2026-12-20 (`spec/evidence`). Os 67 códigos `CN` vigentes são iguais à tabela abaixo, e os códigos de município são iguais ao DTB 2025. Ver `areaCode`. |
| `dr-a15` | Compilação secundária de pesquisa (dez. 2026), seção A15 (Pix), chave de telefone E.164 | 2 | forma E.164 | read | Fonte da forma E.164 `+55`. O padrão de chave Pix que ela imprime é de chave Pix, não desta função. |
| `anatel-res-794-2026` | Resolução Anatel 794, de 06/11/2026 | 1 | art. 1 | read | Texto lido em 21/12/2026 (`spec/evidence`). Altera só o RGST (Res. 777) para incluir os arts. 179-A a 179-C sobre Usuários Visitantes. Nenhuma regra de numeração depende dela. |

O que as fontes **não** resolvem: a lista oficial dos 67 DDDs (a Res. 749 não tem lista de DDDs; `pgcn.zip` ainda não foi processado), a data de 06/11/2016 (não consta na Res. 749) e a lista de códigos de utilidade pública de 3 dígitos válidos (o art. 14 delega a atos específicos da Anatel).

Citações erradas, revogadas ou sem apoio, não readicionar:

- **Res. Anatel 755/2022 (`anatel-res-755-2022`):** revogada pela Res. Anatel 768, de 19/08/2024. O art. 6 revogava o anexo de numeração da Res. 749 em 30 dias. Nenhuma regra abaixo depende dela.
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
| `phone.isValidLandline` | predicate | `(value: string) -> bool` | nenhuma | nenhum (devolve `false`) |
| `phone.isValidMobile` | predicate | `(value: string) -> bool` | nenhuma | nenhum (devolve `false`) |
| `phone.isValidService` | predicate | `(value: string) -> bool` | nenhuma | nenhum (devolve `false`) |
| `phone.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` (R11) |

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
| `phone.R2` | Separadores são `(`, `)`, `-` e espaço, em qualquer posição, quantas vezes for. O `+` não é separador: só é aceito como o `+55` inicial removido pela R9. Qualquer outro `+`, e qualquer outro símbolo, torna o valor inválido para `isValid`, `format` e `parse` | todos | C-NORM-3 (ver Ponto em aberto 2) | convention | n/a |
| `phone.R3` | O DDD (os 2 primeiros dígitos da forma canônica) tem de ser um dos 67 códigos da tabela abaixo | isValid, isValidLandline, isValidMobile | `anatel-pgcn` (coluna `CN` das linhas vigentes, lido em 2026-12-20; ver `areaCode.R1`); `dr-a11` (mesmos 67 códigos; a Res. 749 não contém lista de DDDs) | official | read |
| `phone.R4` | Assinante móvel: 9 dígitos. Hoje (Res. 749/2022 art. 12 I a): primeiro dígito `7`, `8` ou `9` (SMP; `700` SMGS). A partir de 01/03/2027 (Res. 777/2025 art. 22): `8` ou `9` (SMP) e `6` (SCM); `700` SMGS/SMP satélite. A data de 06/11/2016 (nono dígito em todo o país) vem de site secundário via `dr-a11`, não da Res. 749 | isValid, format, generate | `anatel-res-749-2022` art. 12 I a; `anatel-res-777-2025` art. 22; `dr-a11` (data de 2016) | official | cited (data de 2016) |
| `phone.R5` | Assinante fixo: 8 dígitos. Hoje (Res. 749/2022 art. 11 I a): primeiro dígito `2` a `6` (STFC/SCM). A partir de 01/03/2027 (Res. 777/2025 art. 21): primeiro dígito `2` a `5` (STFC) | isValid, format | `anatel-res-749-2022` art. 11 I a; `anatel-res-777-2025` art. 21 | official | read |
| `phone.R6` | `isValid` é verdadeiro quando valem R1, R2 e R3 e o número do assinante cumpre R4 (9 dígitos) ou R5 (8 dígitos). Um valor de 10 dígitos com assinante no formato móvel, ou de 11 dígitos com assinante no formato fixo, é inválido. `isValid` não aceita números de serviço | isValid | R1-R5; exclusão de serviço é convenção | convention | n/a |
| `phone.R7` | Números de serviço (`isValidService`, ver R15 e R16): CNG tem séries `300`, `303`, `500`, `800` e `900` em 10 dígitos (11 dígitos com o prefixo nacional `0`, art. 28). Códigos de utilidade pública (SUP) têm 3 dígitos (`1N2N1`), com possíveis dígitos de extensão (art. 14 §3). A lista de códigos de utilidade válidos é deixada a atos específicos da Anatel (art. 14) | isValidService | `anatel-res-749-2022` art. 9 II, arts. 13-14, 18, 28 | official | read (lista de códigos de utilidade: unconfirmed) |
| `phone.R8` | A checagem de DDD é sempre ligada (DEC-18). `phone.isValid` não recebe `mode`. O modo estrito/permissivo da DEC-65 vale só para chaves Pix (`pixKey`) | isValid | DEC-18; DEC-65 | convention | n/a |
| `phone.R9` | `removeInternationalDialingCode`: depois do trim, um `+55` inicial é removido e o resto do valor volta sem mudança (separadores mantidos). Um `55` sem `+` não é removido. Valor sem prefixo `+55` volta sem mudança. Valor vazio, ou sem nada depois da remoção, lança `invalid_input` (C-ERR-1) | removeInternationalDialingCode | forma `+55`: `dr-a15` (forma E.164). `55` sem `+` não é removido: DDD 55 está na tabela (RS) | convention | cited (só a forma `+55`) |
| `phone.R10` | `format` confere R1 e a regra do assinante (R4 ou R5). Separadores fora da lista (casos 0007 e 0008, `+55 11 99999-9999` e `11/3333-3333`) já falham antes, em R2. Não confere R3 (C-SIG-2: só forma). Devolve `DD NNNN-NNNN` para número fixo (assinante de 8 dígitos, R5) e `DD NNNNN-NNNN` para número móvel (assinante de 9 dígitos, R4): um espaço depois do DDD e um hífen antes dos quatro últimos dígitos. São os casos de `phone.format`, que as dez linguagens passam | format | C-SIG-2; máscara dos exemplos de `dr-a11` | convention | cited (exemplos) |
| `phone.R11` | `parse` devolve a forma canônica (C-NORM-6) de um valor que passa as checagens de forma da R10. Não confere R3 | parse | C-SIG-2, C-NORM-6 | convention | n/a |
| `phone.R12` | `generate` devolve um número móvel válido: DDD escolhido entre os 67 códigos, assinante com 9 dígitos começando por `9`. Sai na forma canônica, a menos que `formatted: true`. Só dados de teste: um número gerado pode pertencer a uma pessoa real | generate | C-SIG-5, C-MODE-3 | convention | n/a |

| `phone.R13` | `isValidLandline` devolve verdadeiro quando R1, R2 e R3 valem e o número de assinante atende a R5 (8 dígitos, primeiro dígito de 2 a 6 hoje). Número móvel ou de serviço dá falso | isValidLandline | R1-R3, R5; `anatel-res-749-2022` art. 11 I a | convention | - |
| `phone.R14` | `isValidMobile` devolve verdadeiro quando R1, R2 e R3 valem e o número de assinante atende a R4 (9 dígitos, primeiro dígito 7, 8 ou 9 hoje). Número fixo ou de serviço dá falso | isValidMobile | R1-R4; `anatel-res-749-2022` art. 12 I a | convention | - |
| `phone.R15` | `isValidService` devolve verdadeiro para um valor com exatamente 10 dígitos depois do trim e dos separadores (R2), cujos três primeiros dígitos são `300`, `303`, `500`, `800` ou `900` (as séries CNG do art. 18 I a V). Sem conferência de DDD: CNG não tem DDD. Valor com `0` no início (os 11 dígitos discados do art. 28) dá falso: o prefixo nacional não é tratado | isValidService | `anatel-res-749-2022` art. 18 I a V, art. 28 | official | read |
| `phone.R16` | `isValidService` dá falso para os códigos de utilidade pública de 3 dígitos (SUP, arts. 9 II e 13-14). A lista de códigos SUP válidos fica a cargo de atos específicos da Anatel (art. 14, ponto em aberto 8), então a função ainda não aceita nenhum código SUP | isValidService | `anatel-res-749-2022` art. 14 (lista deixada a atos); escolha de escopo | convention | - |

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

## Mudança conhecida, ainda não em vigor

Em 01/03/2027 entram as faixas da Res. Anatel 777/2025 (arts. 21-22, Acórdão 202/2025): fixo `2` a `5` (STFC, `phone.R5`), móvel `8` e `9` (SMP, `phone.R4`) e `6` (SCM). Até essa data valem as faixas da Res. 749/2022 acima, e `isValid`, `format` e `generate` seguem essas. Nenhuma regra com data existe ainda (C-SIG-11). Como codificar a mudança está no ponto em aberto 9.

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
| `1133333333` | isValidLandline | verdadeiro | R13 | derived | assinante fixo do exemplo `dr-a11` |
| `11 99999-9999` | isValidLandline | falso | R13 | derived | assinante móvel |
| `11999999999` | isValidMobile | verdadeiro | R14 | derived | assinante móvel do exemplo `dr-a11` |
| `1133333333` | isValidMobile | falso | R14 | derived | assinante fixo |
| `3001234567` | isValidService | verdadeiro | R15 | derived | série CNG 300 |
| `8001234567` | isValidService | verdadeiro | R15 | derived | série CNG 800 |
| `1001234567` | isValidService | falso | R15 | derived | série 100 não é série CNG |
| `190` | isValidService | falso | R16 | derived | código SUP de 3 dígitos, ainda não aceito |
| `11 3333-3333` | parse | `1133333333` | R11 | convention | C-NORM-6 |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` funciona, `parse(format(parse(x))) == parse(x)`, e `isValid(x) == isValid(format(parse(x)))`. `isValid(generate()) == true` para todo sorteio.

## Pontos em aberto

1. **Checagem de DDD fixa (DEC-18).** `phone.isValid` sempre checa o DDD. O modo estrito/permissivo vale só para chaves Pix de telefone (DEC-65).
2. **`+` não é separador (DEC-32).** `+` só é aceito como `+55` inicial (R9), então `+1 (2)99999-9999` é inválido.
3. **`55` sem `+`.** A R9 não remove um `55` sem `+`, porque o DDD 55 (RS) existe. Em aberto: confirmar.
4. **Zero de tronco e códigos de operadora.** A discagem de longa distância (`0` mais código de operadora mais DDD) não está em nenhuma fonte que temos. Esses valores são inválidos hoje. Em aberto: a v1 precisa disso? Se precisar, falta uma fonte.
5. **Escopo do `isValid`.** A R6 faz `isValid` = fixo ou móvel, e rejeita números de serviço. Isso é convenção. Em aberto: confirmar esse escopo.
6. **Máscara de exibição.** Decidida: a forma da R10 (`DD NNNN-NNNN` e `DD NNNNN-NNNN`, com espaço e hífen). É a saída que as dez linguagens dão hoje nos casos de `phone.format`. A forma com parênteses `(11) 99999-9999` não está nesses casos e não é usada.
7. **Anatel lida, lacuna de DDDs.** `anatel-res-749-2022` e `anatel-res-777-2025` estão em `read` (`spec/evidence`), mas a Res. 749 não tem lista de DDDs nem a data de 06/11/2016. Os 67 códigos foram conferidos contra a coluna `CN` do `pgcn.zip` em 2026-12-22 (`areaCode.R1`), então `phone.R3` é `official`.
8. **Códigos de utilidade.** A R7 dá a estrutura (3 dígitos, possíveis extensões), mas o art. 14 delega a lista de códigos válidos a atos específicos da Anatel. Em aberto: quais códigos de utilidade são válidos? Precisa existir antes de `isValidService` ter doc.
9. **Res. 777/2025 e 794/2026.** Os arts. 21-23 da Res. 777 alteram os arts. 11, 12 e 21 da Res. 749 a partir de **01/03/2027** (fixo `2`-`5`, móvel `8`-`9`, SCM `6`). A Res. 794 altera só Usuários Visitantes (arts. 179-A a 179-C do RGST). **Decisão para este contrato:** `isValid`, `format` e `generate` seguem as faixas da Res. 749 vigentes hoje (R4, R5). Regras não levam data (C-SIG-11), então as faixas de 2027 precisam de novos ids de regra, ou de uma linha de dados com `validFrom`, antes de **01/03/2027**. Ainda não estão codificadas. Uma decisão é necessária antes dessa data.
10. **Registros de fonte (resolvido).** `sources.json` já registra o status `read` e as lacunas de `anatel-res-749-2022`, `anatel-res-777-2025`, `anatel-res-794-2026` e a revogação de `anatel-res-755-2022`.
11. **Tipo do generate.** A R12 gera só números móveis. Em aberto: `generate` também deve devolver fixos?
12. **Chaves de telefone Pix (fora desta função).** O padrão da compilação para chaves de telefone Pix (`^\+55[1-9]{2}9\d{8}$`, `dr-a15` forma E.164) aceita só números móveis. Em aberto: como o doc da `pixKey` deve tratar isso, incluindo o modo da DEC-65?
13. **Números ativos.** `isValid` não verifica se o número está atribuído ou ativo. Nenhuma fonte dá uma consulta, e nenhuma está prevista.
