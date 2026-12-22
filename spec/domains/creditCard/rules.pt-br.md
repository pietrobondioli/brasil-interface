# Número de Cartão de Crédito (`creditCard`)

> Catálogo (gerado, não editar): família `payments` · `creditCard.isValid` (consensus, unconfirmed, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O número de cartão (PAN, Primary Account Number) identifica a conta de um cartão de pagamento. Tem de 12 a 19 dígitos. O último dígito é um dígito verificador, calculado pelo algoritmo de Luhn (módulo 10). O padrão é da ISO/IEC 7812-1, que é paga e não foi lida. Não existe lei brasileira sobre a aritmética desses números. Por isso as regras deste documento são de consenso, com fonte secundária.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `dr-a17` | Compilação secundária de pesquisa (dez. 2026), seção A17 (cartões de crédito) | 2 | Seção A17: 12 a 19 dígitos; último dígito pelo Luhn (módulo 10); ISO/IEC 7812-1 citada; uso da detecção offline só para UX | read | Cita a ISO/IEC 7812-1, mas não reproduz o texto. Conferida por consistência interna, não como autoridade |
| `iso-iec-7812-1` | ISO/IEC 7812-1:2017 (norma paga) | 2 | Não lida | unconfirmed | Arquivo ausente. Fonte citada por `dr-a17`, não lida |

O que as fontes **não** resolvem: os passos exatos do Luhn (dobrar cada segundo dígito, subtrair 9 acima de 9). A seção A17 cita o algoritmo, mas não descreve os passos. Os passos em R4 são a nossa leitura do método. O uso dos prefixos de bandeira (BIN ou IIN) vem de tabelas de adquirentes, e nenhuma delas foi lida como fonte oficial (DEC-117).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `creditCard.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 e C-NORM-8. C-NORM-5 não se aplica (só dígitos).
- Separadores (C-NORM-3): só o espaço ASCII (`creditCard.R2`). Hífen, ponto e barra são caracteres inválidos.
- Alfabeto: dígitos ASCII `0`-`9`.
- Tamanho: de 12 a 19 dígitos depois da normalização (`creditCard.R1`). Sem preenchimento (C-NORM-7).
- Forma canônica: os dígitos, sem espaços. Exemplo: `4111111111111111`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `creditCard.R1` | Depois da normalização, o valor tem de 12 a 19 dígitos ASCII | isValid | `dr-a17` (A17: "PANs de 12 a 19 dígitos"); `iso-iec-7812-1` (citada por `dr-a17`) | consensus | cited |
| `creditCard.R2` | Só o espaço ASCII é separador. Qualquer outro caractere torna o valor inválido | isValid | C-NORM-3 | convention | n/a |
| `creditCard.R3` | O último dígito é o verificador. O valor passa quando a soma S de Luhn (R4) é divisível por 10 (S mod 10 = 0) | isValid | `dr-a17` (A17: "último dígito pelo Algoritmo de Luhn (Módulo 10)"); `iso-iec-7812-1` (citada) | consensus | cited |
| `creditCard.R4` | Passos de Luhn. Começando pelo dígito mais à direita, dobra-se o segundo, o quarto, o sexto dígito, e assim por diante, sempre contando da direita. Se o dobro passa de 9, subtrai-se 9. S = soma de todos os dígitos depois dessa conta | isValid | Nenhuma fonte lida descreve os passos. Leitura nossa do método de Luhn | consensus | unconfirmed |
| `creditCard.R5` | Um valor só de zeros, com tamanho válido, passa (S = 0). Nenhuma regra o rejeita | isValid | Convenção deste documento (sem fonte) | convention | n/a |
| `creditCard.R6` | Não há checagem de bandeira, BIN, IIN nem emissor (DEC-117). Um número que passa no Luhn pode não existir | isValid | DEC-117; `dr-a17` (a detecção offline serve só à experiência do usuário) | convention | n/a |
| `creditCard.R7` | `isValid` devolve `true` quando R1 a R4 valem, e `false` caso contrário. Um valor ruim nunca levanta erro (C-SIG-1) | isValid | C-SIG-1 | convention | n/a |

Exemplo trabalhado (`4111111111111111`, 16 dígitos):

- Dígitos dobrados: os 7 `1` nas posições 2, 4, ..., 14 contadas da direita (a posição 1 é o último dígito; cada `1` vira 2), e o `4` na posição 16 (vira 8).
- Dígitos sem dobrar: os 8 `1` restantes.
- S = 7 × 2 + 8 + 8 × 1 = 30. S mod 10 = 0, então R3 vale.

## Casos de borda

- `""` e `"   "`: `isValid` false (R1). Convenção.
- `"4111 1111 1111 1111"`: válido. O espaço é separador (R2).
- `"4111-1111-1111-1111"` e `"4111.1111.1111.1111"`: inválidos (R2). Não há regra de separador por fonte, então a recusa é convenção.
- `"411111111111"` (12 dígitos): tamanho certo, mas S não é divisível por 10. `isValid` false (R3). `"411111111117"` (mesmo valor com o dígito verificador certo) é válido.
- `"41111111111"` (11 dígitos): inválido (R1).
- `"0000000000000000"`: válido (R5). Soma 0, e nenhuma regra rejeita.
- `"４１１１１１１１１１１１１１１１"` (dígitos de largura cheia): inválido (C-NORM-4).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `4111111111111111` | isValid | true | R1-R5, R7 | derived | soma 30 (R4) |
| `4111111111111112` | isValid | false | R3 | derived | soma 31 |
| `4012888888881881` | isValid | true | R1-R4 | derived | soma 90 |
| `5555555555554444` | isValid | true | R1-R4 | derived | soma 60 |
| `378282246310005` | isValid | true | R1-R4 | derived | 15 dígitos, soma 60 |
| `411111111117` | isValid | true | R1, R3 | derived | 12 dígitos, soma 30 |
| `411111111111` | isValid | false | R3 | derived | 12 dígitos, soma 24 |
| `41111111111` | isValid | false | R1 | derived | 11 dígitos |
| `4111-1111-1111-1111` | isValid | false | R2 | derived | hífen |
| `0000000000000000` | isValid | true | R5 | derived | soma 0 |

Os números de teste das bandeiras (por exemplo `4111111111111111`) passam no Luhn. `isValid` não os separa dos números reais (R6). Use-os como dado de teste, não como prova de que um cartão existe.

## Pontos em aberto

1. **Passos do Luhn (R4) não lidos.** A ISO/IEC 7812-1 é paga e não foi lida. Próximo passo: ler a norma, ou achar um texto gratuito que descreva o método.
2. **Bandeira e BIN** (DEC-117). A detecção offline serve à interface, não à decisão de roteamento. Essa decisão cabe à tabela do adquirente.
3. **Tamanho de 12 a 19.** Vem de `dr-a17`. Se a ISO/IEC 7812-1 aceitar outro tamanho, R1 muda como versão menor (C-VER-2).
4. **Separadores.** Só o espaço é aceito. Nenhuma fonte lida define os separadores de cartão, então a recusa de hífen é convenção.
