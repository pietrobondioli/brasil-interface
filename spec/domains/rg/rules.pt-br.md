# RG (`rg`)

> Catálogo (gerado, não editar): família `check-digit-documents` · `rg.format` (consensus, cited, ainda sem contrato), `rg.generate` (consensus, cited, ainda sem contrato), `rg.isValid` (consensus, cited, ainda sem contrato), `rg.parse` (consensus, cited, ainda sem contrato)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O RG (Registro Geral) é o número da carteira de identidade emitida por cada órgão de segurança estadual (SSP, IGP, IIRGD, IFP e outros). Não há formato federal de RG: cada UF definiu o seu. A Carteira de Identidade Nacional (CIN, Decreto 10.977/2022) usa o CPF como número, não o RG; por isso uma CIN não é um RG, e as regras de CPF (`cpf`) valem para a CIN. Este domínio cobre os números de RG estaduais que têm formato ou dígito verificador nas fontes que temos: SP, RJ e MG. Toda outra UF tem só a forma (DEC-56).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `decreto-10977-2022` | Decreto 10.977/2022 (CIN) | 1 | número da CIN (artigo sobre o número da carteira) | cited | A CIN usa o CPF como número nacional ("inscrição no Cadastro de Pessoas Físicas - CPF como registro geral nacional"). Só o escopo é tirado daqui. O texto foi lido em parte |
| `dr-a5` | Compilação secundária de pesquisa (dez. 2026), seção A5 (RG e CIN) | 2 | Seção A5 | read | Traz os algoritmos de SP, RJ e MG, com um exemplo verificado cada, e a forma das outras UFs. Consenso de Tier 2. Conferida por consistência interna, não como autoridade. As afirmações sobre outras UFs não são adotadas (ponto em aberto 3) |

O que as fontes **não** resolvem: nenhuma lei ou instrução estadual de SP, RJ ou MG foi lida, por isso nenhuma regra aqui tem o rótulo `official`. Os dígitos verificadores são o consenso de Tier 2 de `dr-a5` (DEC-56). Nenhum documento de RG real foi usado como vetor de teste (nota do catálogo).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `rg.isValid` | predicate | `(value: string, uf: string, options?) -> bool` | `checkDigit: bool = true` | `invalid_argument` (UF desconhecida ou opção ruim), `unsupported` (`checkDigit` true para UF sem regra, R9) |
| `rg.format` | format | `(value: string, uf: string) -> string` | nenhuma | `invalid_input`, `invalid_argument` (UF desconhecida) |
| `rg.parse` | parse | `(value: string, uf: string) -> string` | nenhuma | `invalid_input`, `invalid_argument` (UF desconhecida) |
| `rg.generate` | generate | `(options?) -> string` | `uf: string` (ausente significa uma UF aleatória entre SP, RJ e MG), `formatted: bool = false` | `invalid_argument` (UF desconhecida ou opção ruim), `unsupported` (UF diferente de SP, RJ e MG) |

`uf` é argumento obrigatório das três funções de valor, porque o formato e o dígito verificador dependem da UF (C-SIG-9). É opção de `generate` só, porque `generate` pode escolher a UF sozinho.

## Normalização

- Valem para o valor C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-5 e C-NORM-6.
- UF: duas letras ASCII, com trim, sem diferença de maiúsculas (C-NORM-9). Os 27 códigos são os de C-NORM-9.
- Separadores (C-NORM-3): `.`, `-` e espaço ASCII, em qualquer posição. `/` não é separador.
- Caixa (C-NORM-5): letras ASCII viram maiúsculas. Assim `x` na posição do dígito de SP vale, e `m` no valor de MG vira o prefixo `M`.
- Alfabeto: dígitos ASCII. A posição do dígito de SP pode ser também `X`. Para outras UFs (R8), letras e dígitos ASCII.
- Forma canônica: SP, 9 caracteres (`120300011`); RJ, 8 caracteres (`27998111`); MG, `M` seguido de 8 dígitos (`M27998111`), com o `M` acrescentado quando a entrada não o tem; outras UFs, o valor normalizado.
- Máscaras de exibição: SP `dd.ddd.ddd-d`; RJ `d.ddd.ddd-d`; MG nenhuma (mostra-se a forma canônica); outras UFs nenhuma.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `rg.R1` | Normalização como acima. A UF tem trim e caixa normalizada; o valor tem separadores e caixa normalizados | all | C-NORM-2, C-NORM-3, C-NORM-5, C-NORM-9 | convention | n/a |
| `rg.R2` | Forma de SP: oito dígitos e um caractere verificador, dígito 0-9 ou `X`. Nove caracteres. Só o último caractere pode ser `X`. Máscara `dd.ddd.ddd-d` | format, parse, isValid (uf SP) | `dr-a5` (A5, SP) | consensus | cited |
| `rg.R3` | Verificação de SP: pesos 2,3,4,5,6,7,8,9 nos oito dígitos; s = Σ; r = s mod 11; verificador = 11 − r, com 11 dando `0` e 10 dando `X` (tabela de restos abaixo). O caractere verificador tem de ser igual a esse valor | isValid, generate (uf SP) | `dr-a5` (A5, SP) | consensus | cited |
| `rg.R4` | Forma de RJ: sete dígitos e um dígito verificador 0-9. Oito dígitos. Máscara `d.ddd.ddd-d` | format, parse, isValid (uf RJ) | `dr-a5` (A5, RJ) | consensus | cited |
| `rg.R5` | Verificação de RJ: pesos 2,1,2,1,2,1,2 pela direita nos sete dígitos. Cada produto p é p se p < 10, senão a soma dos seus dois dígitos; s = Σ; dv = (10 − (s mod 10)) mod 10 | isValid, generate (uf RJ) | `dr-a5` (A5, RJ) | consensus | cited |
| `rg.R6` | Forma de MG: um `M` opcional, depois oito dígitos (sete dígitos e um dígito verificador). Forma canônica `M` e oito dígitos, sem separadores | format, parse, isValid (uf MG) | `dr-a5` (A5, MG) | consensus | cited |
| `rg.R7` | Verificação de MG: igual a R5, nos sete dígitos que seguem o `M` opcional | isValid, generate (uf MG) | `dr-a5` (A5, MG) | consensus | cited |
| `rg.R8` | Outras UFs, só forma (DEC-56): depois de R1 o valor não é vazio e tem só letras e dígitos ASCII. Sem máscara e sem regra de tamanho (ponto em aberto 3). `format` e `parse` devolvem o valor normalizado | format, parse, isValid (outras UFs, `checkDigit` false) | DEC-56; C-SIG-2 | convention | n/a |
| `rg.R9` | Dígito verificador de outras UFs: `isValid` com `checkDigit` true gera `unsupported` para essa UF, qualquer que seja o valor. Com `checkDigit` false, vale R8 | isValid (outras UFs) | DEC-56; DEC-70 | convention | n/a |
| `rg.R10` | `generate` sem `uf` escolhe SP, RJ ou MG ao acaso. O resultado satisfaz R2-R3, R4-R5 ou R6-R7, e é canônico a não ser que `formatted` seja true. `uf` de outra UF gera `unsupported`. Só dados de teste: um valor gerado pode pertencer a uma pessoa real | generate | C-SIG-5, C-SIG-9, DEC-56 | convention | n/a |

Tabela de restos para R3 (nenhum padrão é presumido):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| verificador | 0 | X | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Exemplos trabalhados:

- R3, `12.030.001-1`: 1·2 + 2·3 + 0·4 + 3·5 + 0·6 + 0·7 + 0·8 + 1·9 = 32. r = 32 mod 11 = 10. verificador = 1. Confere.
- R5, `2.799.811-1`: pela direita, os dígitos 1,1,8,9,9,7,2 com pesos 2,1,2,1,2,1,2 dão os produtos 2, 1, 16, 9, 18, 7, 4. Produtos de dois dígitos são somados (16 → 7, 18 → 9). s = 2+1+7+9+9+7+4 = 39. dv = (10 − 9) mod 10 = 1. Confere.

## Casos de borda

- `""` e `"   "` com UF válida: `isValid` false; `format` e `parse` geram `invalid_input`. Convenção.
- `"12.030.001-1"`, `"120300011"`, `"12030001-1"`, `" 12.030.001-1 "` com uf `SP`: todos válidos (R1, R2, R3).
- `"24.598.981-x"` com uf `SP`: válido. O `x` minúsculo vira `X` (R1), e `X` é verificador válido (r = 1).
- `"24.598.981-1"` com uf `SP`: verificador errado. `isValid` false (R3). `format` ainda devolve `24.598.981-1` (R2), só forma.
- `"24.598.98X-1"` com uf `SP`: `X` numa posição de dígito. `isValid` false (R2). `format` gera `invalid_input`.
- `"12.345.678-2"`, `"11.111.111-0"`, `"24.598.973-0"`, `"24.598.981-X"`: válidos. Cobrem os verificadores 2, 0, 0 e X (R3).
- `"2.799.811-1"` e `"1.234.567-4"` com uf `RJ`: válidos. `"2.799.811-2"`: inválido (R5).
- `"M27998111"`, `"m27998111"` e `"27998111"` com uf `MG`: válidos. `parse` devolve `M27998111` para os três (R6). `"M2799811"` (sete dígitos): forma inválida (R6).
- `"1234567890"` com uf `RS`: `format` devolve `1234567890` (R8). `isValid` com `checkDigit` false é `true`. `isValid` com o `checkDigit` padrão true gera `unsupported` (R9).
- uf `" sp "`: tirada de espaços e normalizada para `SP` (C-NORM-9). uf `"XX"`: desconhecida, `invalid_argument` em todas as funções.
- Um CPF dado como valor com uf `SP` (11 dígitos): inválido, porque um valor de SP tem nove caracteres (R2). Um número de CIN é um CPF e tem de ser conferido com `cpf`.
- `generate` com `uf` `RS`: `unsupported`. `generate` com `uf` `sp` e `formatted` true: um valor que casa com `^\d{2}\.\d{3}\.\d{3}-[\dX]$` e `isValid` true (R10).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `12.030.001-1` (SP) | isValid | true | R2, R3 | secondary | `dr-a5` (A5, s = 32, verificador 1) |
| `24.598.973-0` (SP) | isValid | true | R3 (r = 0) | secondary | `dr-a5` (A5, s = 275, verificador 0) |
| `24.598.981-X` (SP) | isValid | true | R3 (r = 1, verificador X) | secondary | `dr-a5` (A5, verificador X) |
| `12.345.678-2` (SP) | isValid | true | R3 (r = 9) | derived | calculado de R3 |
| `24.598.981-1` (SP) | isValid | false | R3 | derived | verificador esperado X |
| `2.799.811-1` (RJ) | isValid | true | R4, R5 | secondary | `dr-a5` (A5, s = 39, dv 1) |
| `1.234.567-4` (RJ) | isValid | true | R5 | derived | calculado de R5 |
| `2.799.811-2` (RJ) | isValid | false | R5 | derived | esperado 1 |
| `M27998111` (MG) | isValid | true | R6, R7 | secondary | `dr-a5` (A5, exemplo de MG) |
| `M2799811` (MG) | isValid | false | R6 | convention | forma |
| `1234567890` (RS) | format | `1234567890` | R8 | convention | só forma (DEC-56) |
| `1234567890` (RS) | isValid, `checkDigit` false | true | R8 | convention | só forma (DEC-56) |
| `1234567890` (RS) | isValid, padrão | `unsupported` | R9 | convention | DEC-56, DEC-70 |
| `12.030.001-1` (SP) | parse | `120300011` | R2 | convention | C-NORM-6 |
| `27998111` (MG) | parse | `M27998111` | R6 | convention | C-NORM-6 |
| `{formatted: true}` (uf SP) | generate | casa com `^\d{2}\.\d{3}\.\d{3}-[\dX]$`, `isValid` true | R3, R10 | model | propriedade |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x, uf)` dá certo, `parse(format(x, uf), uf) == parse(x, uf)` e `isValid(format(x, uf), uf) == isValid(x, uf)`.

## Pontos em aberto

1. **CIN é um CPF.** O número da CIN é o CPF (Decreto 10.977/2022). Confira-o com `cpf`. `rg` não cobre a CIN, e nenhuma regra aqui vale para uma CIN.
2. **Padrão de `checkDigit` (DEC-101).** Os documentos aplicam o `checkDigit` padrão true, então `isValid` para uma UF sem regra gera `unsupported`, a não ser que quem chama passe `checkDigit: false`. O catálogo diz "format-only check; option checkDigit raises unsupported", o que se lê do mesmo jeito. A alternativa é o padrão false, que deixaria de conferir o dígito de SP, RJ e MG a não ser que pedido. Pietro decide.
3. **Tamanhos das outras UFs.** `dr-a5` dá tamanhos para RS (10), PR (8), BA (10), AC (6), AL e DF (7), e diz que o resto é "tipicamente até 9". Nenhum é adotado aqui. Adotar qualquer um exige DEC próprio e a lei daquela UF lida. R8 não tem regra de tamanho até lá.
4. **Sem texto de Tier 1.** As regras de SP, RJ e MG apoiam-se em `dr-a5`. As leis estaduais (IIRGD, IFP e Detran-RJ, PCMG) não foram lidas, por isso não se reivindica o rótulo `official`.
5. **Sem vetor de RG real.** O catálogo diz isso. Os exemplos acima vêm de `dr-a5` ou são calculados por nós, não de documento.
