# IBAN brasileiro (`iban`)

> Catálogo (gerado, não editar): família `payments` · `iban.format` (official, read, ainda sem contrato), `iban.getInfo` (consensus, cited, ainda sem contrato), `iban.isValid` (consensus, cited, ainda sem contrato), `iban.parse` (official, read, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O IBAN brasileiro é o identificador de conta bancária para transferências internacionais. As associações bancárias definiram o formato em consenso e o BCB o registrou (Circular 3.625, de 14/02/2013). O código tem 29 caracteres: `BR`, dois dígitos verificadores, o ISPB do banco (8), a agência (5), a conta com seu dígito (10), o tipo da conta (1) e o titular (1). O BCB exige tamanho fixo e letras maiúsculas.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `bcb-iban-guideline` | Diretrizes de Implementação do IBAN para o Brasil, Circular BCB 3.625 (14/02/2013) | 1 | p. 2 (Formação do IBAN, quantidade de caracteres); p. 3 (requisitos suplementares: maiúsculas, tamanho fixo, formato impresso) | read | Lida no texto arquivado. Traz o layout, o tamanho fixo, o intervalo 02 a 98 e a referência ao mod 97. Não traz as etapas do cálculo nem o valor das letras: isso vem da ISO 13616, que não está arquivada. Não define a ordem dos titulares 3 a 9 nem o dicionário de tipos de conta |

O que a fonte **não** resolve: as etapas do dígito verificador (ISO 13616 e ISO 7064, citadas pelo BCB e não lidas). Por isso a regra R4 é `consensus` e `cited`. O registro de participantes da SWIFT, que o BCB indica, não pôde ser lido: a requisição com curl devolveu HTTP 403.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `iban.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `iban.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `iban.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `iban.getInfo` | inspect | `(value: string) -> IbanInfo` | nenhuma | `invalid_input`, `invalid_check_digit` |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-5 e C-NORM-7.
- Separadores (C-NORM-3): o espaço ASCII, em qualquer posição. O ponto e o hífen são caracteres inválidos. A impressão em grupos usa espaço (p. 3).
- Caixa (C-NORM-5): letras ASCII `a`-`z` viram maiúsculas antes de qualquer outra regra. O BCB pede que os validadores não recusem por causa da caixa (p. 3).
- Alfabeto por posição: 1 e 2, letras `A`-`Z` (`BR`); 3 e 4, dígitos; 5 a 27, dígitos; 28, um caractere alfanumérico ASCII (DEC-107); 29, um caractere alfanumérico ASCII (DEC-108).
- Tamanho: exatamente 29 caracteres depois da normalização.
- Forma canônica: 29 caracteres, sem espaço: `BR1800360305000010009795493C1`.
- Máscara de exibição: grupos de quatro caracteres separados por espaço, com o último grupo de um caractere: `BR18 0036 0305 0000 1000 9795 493C 1` (p. 3).

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `iban.R1` | Depois da normalização, o valor tem 29 caracteres | all | `bcb-iban-guideline` (p. 2, "Quantidade total de caracteres: 29"; p. 3, comprimento fixo) | official | read |
| `iban.R2` | Posições 1 e 2 são `BR`, o código do país pela ISO 3166-1 | all | `bcb-iban-guideline` (p. 2) | official | read |
| `iban.R3` | Posições 3 e 4 são dígitos verificadores. O valor deve estar entre 02 e 98. Os valores 00 e 01 são inválidos, qualquer que seja o resto | isValid, getInfo | `bcb-iban-guideline` (p. 2, "faixa de 02 a 98") | official | read |
| `iban.R4` | O par de dígitos verificadores vale quando o número, com `BR` e os dois dígitos movidos para o fim e cada letra trocada pelo número de duas casas (A = 10 a Z = 35), dá resto 1 na divisão por 97. Para calcular o par: DV = 98 − (N mod 97), com N formado pelas posições 5 a 29 seguidas de `1127` (B = 11, R = 27) e `00` | isValid, getInfo | `bcb-iban-guideline` (p. 2, "mod 97 conforme norma ISO 7064"). As etapas e os valores das letras vêm de ISO 13616, não arquivada | consensus | cited |
| `iban.R5` | Posições 5 a 12: ISPB, 8 dígitos ASCII. O valor não é conferido contra a lista de participantes do STR (DEC-109) | all | `bcb-iban-guideline` (p. 2, ISPB) | official | read |
| `iban.R6` | Posições 13 a 17: agência, 5 dígitos ASCII, sem dígito verificador | all | `bcb-iban-guideline` (p. 2) | official | read |
| `iban.R7` | Posições 18 a 27: número da conta, 10 dígitos ASCII, com o dígito verificador da própria conta. Esse dígito não tem regra nas fontes e não é conferido | all | `bcb-iban-guideline` (p. 2) | official | read |
| `iban.R8` | Posição 28: tipo da conta, um caractere alfanumérico ASCII (DEC-107) | all | `bcb-iban-guideline` (p. 2, "1 caractere alfanumérico ... tipo conta"; formato `a1`) | official | read |
| `iban.R9` | Posição 29: titular, um caractere alfanumérico ASCII. A ordem dos titulares (1 o primeiro, 2 o segundo, A a Z a partir do décimo) não é conferida (DEC-108) | all | `bcb-iban-guideline` (p. 2, nota sobre os titulares) | official | read |
| `iban.R10` | Letras ASCII viram maiúsculas antes das demais regras. A caixa nunca é motivo de recusa | all | `bcb-iban-guideline` (p. 3, "Caracteres maiúsculos"); C-NORM-5 | official | read |
| `iban.R11` | `format` devolve os 29 caracteres em grupos de quatro, separados por espaço, com o último grupo de um caractere. Não confere R3 e R4 (C-SIG-2) | format | `bcb-iban-guideline` (p. 3, "Formato impresso"); C-SIG-2 | official | read |
| `iban.R12` | `parse` devolve a forma canônica de um valor que satisfaz R1, R2 e R5 a R10. Não confere R3 e R4 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |
| `iban.R13` | `getInfo` devolve ISPB, agência, conta, tipo e titular do valor. Se R1, R2, R5 a R10 falham, `invalid_input`. Se R3 ou R4 falham, `invalid_check_digit` (C-ERR-1, C-SIG-6) | getInfo | C-ERR-1, C-SIG-6 | convention | n/a |

## Casos de borda

- `""` e `"   "`: `isValid` false; `format` e `parse` dão `invalid_input` (R1). Convenção.
- `"BR18 0036 0305 0000 1000 9795 493C 1"` (com espaços): válido. Igual à forma canônica (R1, R10).
- `"br1800360305000010009795493c1"` (minúsculas): válido. A caixa é normalizada (R10).
- `"BR1800360305000010009795493"` (27 caracteres): inválido (R1).
- `"BR1800360305000010009795493C10"` (30 caracteres): inválido (R1). Sem corte.
- `"PT1800360305000010009795493C1"`: país diferente de `BR`. Inválido (R2).
- `"BR9800360305000010009795493C1"`: dígito verificador errado. `isValid` false (R4). `format` devolve a forma com grupos (R11).
- `"BR0000360305000010009795493C1"` e `"BR0100360305000010009795493C1"`: dígitos verificadores 00 e 01 estão fora do intervalo. Inválidos (R3), mesmo que o resto da conta esteja certo.
- `"BR1800360305000010009795493C1"` com um caractere trocado na agência: o resto da divisão muda e R4 falha. Convenção: o mod 97 pega qualquer troca de um dígito.
- Tipo da conta `"c"` (minúscula): vira `C` (R10). Válido se o resto valer.
- Titular `"0"`: aceito por R9 (alfanumérico). A ordem não é conferida (DEC-108).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `BR1800360305000010009795493C1` | isValid | true | R1 a R10 | derived | calculado com R4 (ISPB 00360305, CAIXA ECONOMICA FEDERAL, no STR) |
| `BR9200000000000010000000001C1` | isValid | true | R1 a R10 | derived | calculado com R4 (ISPB 00000000, BCO DO BRASIL S.A.; agência 00001; conta 0000000001; tipo C; titular 1) |
| `BR9800360305000010009795493C1` | isValid | false | R4 | derived | o par certo é `18` |
| `BR1800360305000010009795493C1` | format | `BR18 0036 0305 0000 1000 9795 493C 1` | R11 | official | `bcb-iban-guideline` (p. 3, grupos de quatro) |
| `br18 0036 0305 0000 1000 9795 493c 1` | parse | `BR1800360305000010009795493C1` | R10, R12 | derived | C-NORM-5 |
| `BR1800360305000010009795493` | isValid | false | R1 | derived | 27 caracteres |
| `BR9200000000000010000000001C1` | getInfo | ISPB `00000000`, agência `00001`, conta `0000000001`, tipo `C`, titular `1` | R13 | derived | componentes de R5 a R9 |
| `BR9800360305000010009795493C1` | getInfo | `invalid_check_digit` | R13 | derived | R4 falha |
| `PT1800360305000010009795493C1` | getInfo | `invalid_input` | R13, R2 | derived | país diferente de BR |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **Algoritmo do dígito verificador** (R4). A fonte lida diz "mod 97 conforme ISO 7064" e o intervalo 02 a 98, mas não as etapas nem as letras. A regra fica `consensus`, `cited`, até uma leitura da ISO 13616 ou do registro da SWIFT. O registro respondeu HTTP 403 ao curl e não foi acessado por outro meio. Quem pode buscar o texto é o Pietro ou o Brave.
2. **Tipo da conta** (DEC-107). O formato diz `a1` (uma letra) e o texto diz "alfanumérico". O dicionário de tipos do Catálogo de Mensagens e de Arquivos do SFN não está arquivado. A recomendação é aceitar uma letra ou um dígito.
3. **Titulares 3 a 9** (DEC-108). O texto define o primeiro, o segundo e a partir do décimo. Os de 3 a 9 não aparecem. A recomendação é aceitar qualquer caractere alfanumérico e não conferir a ordem.
4. **ISPB contra a lista do STR** (DEC-109). O texto diz que o ISPB vem da lista do STR, mas não diz que o validador deva conferir a lista. A recomendação é não conferir. Quem precisa do nome do banco usa `bank.getByIspb`.
5. **Dígito verificador da conta** (posições 18 a 27). O texto diz que o campo tem dígito, mas não diz o algoritmo. Não é conferido (R7).
6. **Versão.** A circular é de 2013. Normas posteriores do BCB sobre o IBAN não foram conferidas.
