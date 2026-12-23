# Número de Cartão de Crédito (`creditCard`)

> Catálogo (gerado, não editar): família `payments` · `creditCard.isValid` (consensus, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O número de cartão (PAN, Primary Account Number) identifica a conta de um cartão de pagamento. Tem de 12 a 19 dígitos. O último dígito é um dígito verificador, calculado pelo algoritmo de Luhn (módulo 10). Não existe lei brasileira sobre a aritmética desses números. Por isso as regras são de consenso, com fonte pública secundária.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `dr-a17` | Compilação secundária de pesquisa (dez. 2026), seção A17 (cartões de crédito) | 2 | Seção A17: 12 a 19 dígitos; último dígito pelo Luhn (módulo 10) | read | Cita a ISO/IEC 7812-1, mas não reproduz o texto |
| `luhn-wikipedia` | Wikipedia, "Luhn algorithm" (en), descrição do método | 3 | Passos: dobrar cada segundo dígito contando da direita; subtrair 9 acima de 9; soma divisível por 10 | read | Descrição pública. Não é a ISO/IEC 7812-1 |
| `stripe-testing-cards` | Stripe, "Testing" (números de cartão de teste publicados pelo provedor) | 2 | Tabela de números de teste por bandeira | read | Números de teste do modo de teste, não cartões reais. Usados só como vetores |
| `iso-iec-7812-1` | ISO/IEC 7812-1:2017 (norma paga) | 2 | Não lida | unconfirmed | Não lida. Arquivo ausente. Citada por `dr-a17` |

O que as fontes **não** resolvem: a norma ISO/IEC 7812-1 não foi lida, então qualquer regra que dependa só dela fica como não confirmada. Os passos de Luhn (R4) vêm da descrição pública da Wikipedia. Os prefixos de bandeira (BIN ou IIN) vêm de tabelas de adquirentes, e nenhuma delas foi lida como fonte oficial (DEC-117).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `creditCard.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 e C-NORM-8. C-NORM-5 não se aplica (só dígitos).
- Separadores (C-NORM-3): só o espaço ASCII (`creditCard.R2`). Hífen, ponto e barra são caracteres inválidos.
- Alfabeto: dígitos ASCII `0`-`9`.
- Tamanho: de 12 a 19 dígitos depois da normalização (`creditCard.R1`). Sem preenchimento (C-NORM-7).
- Forma canônica: os dígitos, sem espaços. Exemplo: `4242424242424242`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `creditCard.R1` | Depois da normalização, o valor tem de 12 a 19 dígitos ASCII | isValid | `dr-a17` (A17: "PANs de 12 a 19 dígitos"); `iso-iec-7812-1` (não lida) | consensus | read (dr-a17); ISO não lida |
| `creditCard.R2` | Só o espaço ASCII é separador. Qualquer outro caractere torna o valor inválido | isValid | C-NORM-3 | convention | n/a |
| `creditCard.R3` | O último dígito é o verificador. O valor passa quando a soma S de Luhn (R4) é divisível por 10 (S mod 10 = 0) | isValid | `dr-a17` (A17: "último dígito pelo Algoritmo de Luhn (Módulo 10)"); `luhn-wikipedia`; `iso-iec-7812-1` (não lida) | consensus | read; ISO não lida |
| `creditCard.R4` | Passos de Luhn. Começando pelo dígito mais à direita, dobra-se o segundo, o quarto, o sexto dígito, e assim por diante, sempre contando da direita. Se o dobro passa de 9, subtrai-se 9. S = soma de todos os dígitos depois dessa conta | isValid | `luhn-wikipedia` (seção "Description"); vetores de `stripe-testing-cards` | consensus | read |
| `creditCard.R5` | Um valor só de zeros, com tamanho válido, passa (S = 0). Nenhuma regra o rejeita | isValid | Convenção deste documento (sem fonte) | convention | n/a |
| `creditCard.R6` | Não há checagem de bandeira, BIN, IIN nem emissor (DEC-117). Um número que passa no Luhn pode não existir | isValid | DEC-117; `dr-a17` (a detecção offline serve só à experiência do usuário) | convention | n/a |
| `creditCard.R7` | `isValid` devolve `true` quando R1 a R4 valem, e `false` caso contrário. Um valor ruim nunca levanta erro (C-SIG-1) | isValid | C-SIG-1 | convention | n/a |

Exemplo trabalhado (`4242424242424242`, 16 dígitos). Contando da direita, a posição 1 é o último dígito. Dobram-se as posições pares. Como todo dígito é `4` ou `2`, o dobro de `4` é `8` (sem subtrair), e o dobro de `2` é `4`:

- Posições pares (dobradas), cada `4` vira `8`: 8 vezes = 64. Cada `2` nas posições ímpares fica `2`: 8 vezes = 16. Soma S = 80.
- S mod 10 = 0, então R3 vale.

## Casos de borda

- `""` e `"   "`: `isValid` false (R1). Convenção.
- `"4242 4242 4242 4242"`: válido. O espaço é separador (R2).
- `"4242-4242-4242-4242"`: inválido (R2). Não há regra de separador por fonte lida, então a recusa é convenção.
- `"4242424242424243"`: inválido (R3). Último dígito errado.
- `"424242424242"` (12 dígitos) e `"4242424242424242428"` (19 dígitos): válidos (R1, R3). Números de teste derivados pela regra de Luhn, não cartões emitidos.
- `"42424242424"` (11 dígitos) e `"42424242424242424242"` (20 dígitos): inválidos (R1).
- `"0000000000000000"`: válido (R5). Soma 0, e nenhuma regra rejeita.
- Valor com letra (`"4242a42424242424"`): `false` (R2, R7). Não levanta erro.
- Dígitos de largura cheia (`４２４２...`): inválidos (C-NORM-4).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

Os vetores de número válido são números de teste publicados pela Stripe (`stripe-testing-cards`). Os inválidos e os de tamanho limite são derivados das regras.

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `4242424242424242` | isValid | true | R1, R3, R4 | secondary | Stripe, Visa |
| `5555555555554444` | isValid | true | R1, R3, R4 | secondary | Stripe, Mastercard |
| `378282246310005` | isValid | true | R1, R3, R4 | secondary | Stripe, American Express (15 dígitos) |
| `6011111111111117` | isValid | true | R1, R3, R4 | secondary | Stripe, Discover |
| `3566002020360505` | isValid | true | R1, R3, R4 | secondary | Stripe, JCB |
| `4000056655665556` | isValid | true | R1, R3, R4 | secondary | Stripe, Visa debit |
| `4000000000000002` | isValid | true | R3, R6 | secondary | Stripe, número que o provedor recusa; passa no Luhn (R6) |
| `4242 4242 4242 4242` | isValid | true | R2 | convention | C-NORM-3 |
| `4242-4242-4242-4242` | isValid | false | R2 | convention | C-NORM-3 |
| `4242424242424243` | isValid | false | R3 | derived | último dígito trocado |
| `424242424242` | isValid | true | R1, R3 | derived | 12 dígitos, S mod 10 = 0 |
| `42424242424` | isValid | false | R1 | derived | 11 dígitos |
| `4242424242424242428` | isValid | true | R1, R3 | derived | 19 dígitos |
| `42424242424242424242` | isValid | false | R1 | derived | 20 dígitos |
| `0000000000000000` | isValid | true | R5 | convention | soma 0 |
| `""` | isValid | false | R1 | convention | vazio |
| `4242a42424242424` | isValid | false | R2, R7 | convention | letra |

## Pontos em aberto

1. **ISO/IEC 7812-1 não lida.** A norma é paga. Enquanto não for lida, R1 e R3 dependem de `dr-a17` e da descrição pública de Luhn. A regra de tamanho (12 a 19) não foi conferida na norma.
2. **Bandeira e BIN** (DEC-117). A detecção offline serve à interface, não à decisão de roteamento. Essa decisão cabe à tabela do adquirente.
3. **Tamanho de 12 a 19.** Vem de `dr-a17`. Se a ISO/IEC 7812-1 aceitar outro tamanho, R1 muda como versão menor (C-VER-2).
4. **Separadores.** Só o espaço é aceito. Nenhuma fonte lida define os separadores de cartão, então a recusa de hífen é convenção.
