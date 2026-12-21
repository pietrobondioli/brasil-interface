# Placa de veículo (`licensePlate`)

> Catálogo (gerado, não editar): família `vehicles` · `licensePlate.convertToMercosul` (consensus, cited, ainda sem contrato), `licensePlate.format` (official, read, ainda sem contrato), `licensePlate.generate` (official, read, ainda sem contrato), `licensePlate.getFormat` (official, read, ainda sem contrato), `licensePlate.isValid` (official, read, ainda sem contrato), `licensePlate.parse` (pendente)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A placa de identificação veicular (PIV) tem 7 caracteres. Há dois formatos em uso. O padrão Mercosul, `LLLNLNN` (três letras, um número, uma letra, dois números), é o das placas emitidas sob a Resolução CONTRAN 969/2022, em vigor desde 01/07/2022 (`dr-a10`). O formato antigo, `LLLNNNN` (três letras e quatro números), continua válido. A placa não tem dígito verificador. O documento cobre só a forma, a máscara de exibição e a conversão. Não diz se uma placa existe ou pertence a um veículo.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `res-contran-969-2022` | Resolução CONTRAN 969/2022 (PIV) | 1 | Art. 1; Art. 2 §3 e §4; Anexo I item 1.2 | read | Anexo I dá o formato `LLLNLNN` e diz que a combinação é aleatória, controlada pelo órgão de trânsito da União. Art. 1 e Art. 2 §3 mantêm o padrão antigo válido. Art. 1 escreve o antigo como `AAA-1111`. Art. 2 §4 diz que o 2.º dígito é trocado na conversão, "conforme Anexo II". O Anexo II não foi extraído |
| `res-contran-231-2007` | Resolução CONTRAN 231/2007 (placas antigas) | 1 | Art. 1 | read | Formato antigo: 3 letras (de 26, repetição permitida) e 4 dígitos |
| `dr-a10` | Compilação secundária de pesquisa (dez/2026), A10 placas e VIN | 2 | Seção A10 | read | Regex `LLLNLNN`, data de vigência, mapa 0-9 para A-J na 5.ª posição (Tier 2, Anexo II não visto) |

O que as fontes **não** resolvem: o Anexo II (tabela de conversão) não foi extraído. O mapa de conversão vem só de `dr-a10`. Nenhuma fonte que temos diz que alguma letra fica fora da placa (ver Pontos em aberto, item 2).

Não citada: Res. CONTRAN 780/2019. O link do DOU está morto, e a revogação por 969/2022 vem só de fontes secundárias (não confirmada).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `licensePlate.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `licensePlate.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `licensePlate.generate` | generate | `(options?) -> string` | `formatted: bool = false`; `plateFormat: enum<mercosul,legacy> = "mercosul"` (`"mercosul"` ou `"legacy"`, nomes escolhidos por esta biblioteca, nenhuma fonte os nomeia) | `invalid_argument` (só opção ruim) |
| `licensePlate.getFormat` | inspect | `(value: string) -> record<LicensePlateFormat>` where `LicensePlateFormat = { format: string }` (`"mercosul"` or `"legacy"`) | nenhuma | `invalid_input` |
| `licensePlate.convertToMercosul` | convert | `(value: string) -> string` | nenhuma | `invalid_input` |
| `licensePlate.parse` | parse · **pendente** | `(value: string) -> string` | nenhuma | `invalid_input` (sem doc de comportamento ainda) |

## Normalização

- Valem C-NORM-1 a C-NORM-4 e C-NORM-8.
- Separadores (C-NORM-3): `-` e espaço ASCII, em qualquer posição (R2).
- Caixa (C-NORM-5, DEC-13): letras ASCII `a`-`z` viram maiúsculas numa única etapa global, depois de tirar os separadores e antes de qualquer outra checagem. Outras letras são inválidas (R3).
- Alfabeto: letras ASCII `A`-`Z` e dígitos ASCII `0`-`9`.
- Tamanho: 7 caracteres depois da normalização. Sem preenchimento (C-NORM-7).
- Forma canônica (C-NORM-6): 7 caracteres, sem separador: `ABC1D23`, `ABC1234`.
- Máscara de exibição (R8): antigo `AAA-1111`; Mercosul `AAA1A11`.

Posições por formato:

| Posição | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Mercosul `LLLNLNN` | letra | letra | letra | dígito | letra | dígito | dígito |
| Antigo `LLLNNNN` | letra | letra | letra | dígito | dígito | dígito | dígito |

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `licensePlate.R1` | Depois da normalização o valor tem 7 caracteres ASCII, letras maiúsculas e dígitos, sem separador | todas | C-NORM-5, C-NORM-6 | convention | - |
| `licensePlate.R2` | Os separadores são `-` e espaço, em qualquer posição e quantidade. Outro caractere torna o valor inválido | todas | C-NORM-3; `res-contran-969-2022` Art. 1 (grafia `AAA-1111`) | convention | - |
| `licensePlate.R3` | Letras ASCII `a`-`z` viram maiúsculas antes de qualquer outra checagem, depois de tirados os separadores. Outras letras são inválidas. `format` devolve maiúsculas | todas | C-NORM-5, DEC-13 | convention | - |
| `licensePlate.R4` | Formato Mercosul `LLLNLNN`: posições 1-3 letras `A`-`Z`; posição 4 dígito; posição 5 letra `A`-`Z`; posições 6-7 dígitos | isValid, format, getFormat, convertToMercosul, generate | `res-contran-969-2022` Anexo I item 1.2; `dr-a10` A10 | official | read |
| `licensePlate.R5` | Formato antigo `LLLNNNN`: posições 1-3 letras `A`-`Z`; posições 4-7 dígitos | isValid, format, getFormat, convertToMercosul, generate | `res-contran-231-2007` Art. 1 | official | read |
| `licensePlate.R6` | `isValid` é verdadeiro se o valor, depois de R1 a R3, casa com R4 ou com R5. Placa no padrão antigo continua válida | isValid | `res-contran-969-2022` Art. 1 e Art. 2 §3 | official | read |
| `licensePlate.R7` | A placa não tem dígito verificador. Nenhuma conta sobre os dígitos entra em `isValid` (C-SIG-2) | isValid, generate | `res-contran-969-2022` Anexo I item 1.2 ("combinação aleatória"); leitura nossa | official | read |
| `licensePlate.R8` | `format` devolve a máscara do formato: antigo `AAA-1111`; Mercosul `AAA1A11`. Antes checa R4 ou R5; se falhar, `invalid_input`. A máscara do antigo vem da grafia do Art. 1. A do Mercosul é escolha desta biblioteca | format | `res-contran-969-2022` Art. 1 (antigo); nenhuma para o Mercosul | convention | - |
| `licensePlate.R9` | `getFormat` devolve `{ format: "mercosul" }` ou `{ format: "legacy" }` para valor que cumpre R4 ou R5. Outro valor: `invalid_input` (C-SIG-6). Tipo de retorno: ver Pontos em aberto, item 4 | getFormat | C-SIG (tipo `inspect`) | convention | - |
| `licensePlate.R10` | `convertToMercosul` de placa antiga (R5 depois de R1 a R3) devolve a forma Mercosul: a posição 5 (o 2.º dígito) vira letra pelo mapa abaixo; as outras posições ficam | convertToMercosul | `dr-a10` A10 (Tier 2); `res-contran-969-2022` Art. 2 §4 (troca do 2.º dígito, "conforme Anexo II") | consensus | cited |
| `licensePlate.R11` | `convertToMercosul` de placa Mercosul devolve a forma canônica, sem mudar a placa (idempotente) | convertToMercosul | convenção | convention | - |
| `licensePlate.R12` | `convertToMercosul` de valor fora de R4 e R5: `invalid_input` | convertToMercosul | C-SIG (tipo `convert`) | convention | - |
| `licensePlate.R13` | `generate` devolve uma placa que cumpre R4 (`plateFormat` padrão `"mercosul"`) ou R5 (`plateFormat: "legacy"`). Cada caractere é sorteado uniformemente na sua classe (letra ou dígito). Forma canônica, salvo `formatted: true` (máscara de R8) | generate | `res-contran-969-2022` Anexo I ("combinação aleatória") para o sorteio; padrão por omissão e uniformidade: convenção | convention | - |

Mapa de conversão de R10 (posição 5, completo; sem mapa padrão):

| Dígito na posição 5 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Letra na posição 5 | A | B | C | D | E | F | G | H | I | J |

Exemplo calculado: `ABC1234`. Posição 5 é `2`, que vira `C`. Resultado: `ABC1C34`.

## Casos de borda

- `""` e `"   "`: `isValid` false; `format`, `getFormat` e `convertToMercosul` lançam `invalid_input` (R1). Convenção.
- `"ABC-1234"`, `"ABC 1234"`, `" ABC1D23 "`: válidos (R2). Convenção.
- `"ABC/1234"` e `"ABC.1234"`: inválidos (R2). Convenção.
- `"abc1d23"`: válida, a mesma placa de `"ABC1D23"` (R3). Convenção, DEC-13.
- `"ABC1DE3"` (letra na posição 6) e `"AB1C234"` (dígito na posição 3): inválidos (R4, R5).
- `"ABC123"` (6 caracteres) e `"ABC12345"` (8): inválidos (R4, R5). Sem preenchimento nem corte (C-NORM-7).
- `"ABC1Ç23"` ou `"ABC١D23"` (dígito árabe-índico): inválidos (C-NORM-4).
- `"ABC1234"` e `"ABC1D23"`: ambos válidos (R6). Placa antiga continua válida.
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).
- Exclusão de letras: nenhuma aplicada. Nenhuma fonte que temos exclui letras da placa. A regra ISO 3779 (sem I, O e Q) é do VIN e não vale para placa sem fonte (Pontos em aberto, item 2).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `ABC1D23` | isValid | true | R4 | derived | calculado de R4 |
| `ABC1234` | isValid | true | R5, R6 | derived | calculado de R5 |
| `ABC-1234` | isValid | true | R2, R5 | convention | C-NORM-3 |
| `abc1d23` | isValid | true | R3, R4 | convention | C-NORM-5, DEC-13 |
| `abc1d23` | format | `ABC1D23` | R3, R8 | convention | C-NORM-5, DEC-13 |
| `ABC1DE3` | isValid | false | R4 | derived | posição 6 deve ser dígito |
| `ABC12345` | isValid | false | R4, R5 | derived | 8 caracteres |
| `AB1C234` | isValid | false | R4, R5 | derived | posição 3 deve ser letra |
| `ABC1234` | format | `ABC-1234` | R8 | derived | máscara do antigo (Art. 1) |
| `ABC1D23` | format | `ABC1D23` | R8 | convention | máscara do Mercosul é escolha desta biblioteca |
| `ABC1D23` | getFormat | `{ format: "mercosul" }` | R9 | convention | tipo de retorno (item 4) |
| `ABC1234` | getFormat | `{ format: "legacy" }` | R9 | convention | tipo de retorno (item 4) |
| `ABC123` | getFormat | erro `invalid_input` | R9 | convention | C-SIG-6 |
| `ABC1234` | convertToMercosul | `ABC1C34` | R10 | derived | mapa de R10 (`dr-a10`, cited) |
| `ABC1034` | convertToMercosul | `ABC1A34` | R10 | derived | 0 vira A |
| `ABC1934` | convertToMercosul | `ABC1J34` | R10 | derived | 9 vira J |
| `ABC-1234` | convertToMercosul | `ABC1C34` | R2, R10 | derived | normalizado antes |
| `ABC1D23` | convertToMercosul | `ABC1D23` | R11 | convention | idempotente |
| `ABC123` | convertToMercosul | erro `invalid_input` | R12 | convention | C-SIG (tipo convert) |
| - | generate | 7 caracteres, `isValid` true, casa com R4 | R13 | model | propriedade (oráculo) |
| `{plateFormat: "legacy"}` | generate | casa com R5, `isValid` true | R13 | model | propriedade |

Propriedades (conformidade, C-SIG-3): para todo `x` válido, `isValid(format(x))` é verdadeiro e `format(x)` normaliza para a mesma forma canônica. Para todo `x` no padrão antigo, `convertToMercosul(x)` casa com R4 e `isValid` é verdadeiro.

## Pontos em aberto

1. **Placa antiga em `isValid` (R6).** A Res. 969/2022 mantém o padrão antigo válido (Art. 1, Art. 2 §3), e este documento aceita os dois formatos. Em aberto: `isValid` deve aceitar só o formato Mercosul? Se sim, R6 muda e `getFormat` do antigo deixa de ser sucesso.
2. **Exclusão de letras.** Em aberto: alguma letra fica fora da placa? Nenhuma fonte que temos diz isso. O Anexo I diz só "combinação aleatória". O VIN exclui I, O e Q pela ISO 3779 (`res-contran-968-2022`, cited, não lida); isso não vale para placa sem fonte.
3. **Anexo II (conversão).** Não extraído. R10 é `consensus` e `cited`: só `dr-a10` traz o mapa 0 a J. Em aberto: `convertToMercosul` sai agora com `consensus`, ou espera o Anexo II de `res-contran-969-2022` ser extraído?
4. **Tipo de retorno de `getFormat`.** Em aberto: `getFormat` devolve o Record usado aqui (`{ format }`), como pede a convenção C-SIG para o tipo `inspect` e como faz `cpf.getInfo`, ou uma string simples `"mercosul"` ou `"legacy"`? O nome do campo `format` é escolha desta biblioteca.
5. **Placas geradas.** Em aberto: a placa gerada deve levar o rótulo de dado de teste? Ela pode ser de um veículo real. C-SIG-5 pede esse rótulo só para documentos. O padrão Mercosul e a opção `format` são convenção.
6. **Máscara do Mercosul (R8).** Em aberto: nenhuma fonte que temos dá a máscara de exibição do formato Mercosul. `AAA1A11` é escolha desta biblioteca até que alguma dê.
