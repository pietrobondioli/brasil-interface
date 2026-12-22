# Número Padrão Internacional do Livro (`isbn`)

> Catálogo (gerado, não editar): família `products` · `isbn.format` (consensus, read, ainda sem contrato), `isbn.getInfo` (consensus, read, ainda sem contrato), `isbn.isValid` (consensus, read, ainda sem contrato), `isbn.parse` (consensus, read, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O ISBN identifica um livro, ou uma edição ou formato específico dele, para um editor específico. A agência internacional ISBN define o padrão, e as agências nacionais atribuem os números. Desde 1º de janeiro de 2007, as agências emitem só ISBN de 13 dígitos. O número tem cinco partes: prefixo GS1 (978 ou 979), grupo de registro, editor, título e dígito verificador. Hífens e espaços são só para leitura.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `isbn-international` | ISBN International Users' Manual, 7ª edição (docx em inglês), arquivado em `isbn-international-users-manual-7ed.docx` | 2 | §5 (intro: 13 dígitos desde 2007, hífen e espaço sem significado); §5.1 (prefixos 978 e 979); §5.5 (dígito verificador); Apêndice A1.1 (passos 1 a 3) | read | Manual da agência, não lei. A página de entrada do manual também está arquivada (parte 1), mas não traz a regra |

O que a fonte **não** resolve: a divisão em grupo de registro, editor, título e edição depende de tabelas de faixas (RangeMessage) que não estão arquivadas. O manual não traz essas tabelas. Também não traz regra de ISBN-10 que possamos verificar: o manual diz que as agências emitem só 13 dígitos.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `isbn.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `isbn.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `isbn.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `isbn.getInfo` | inspect | `(value: string) -> Record` | nenhuma | `invalid_input`, `invalid_check_digit` |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 e C-NORM-8. C-NORM-5 não se aplica (só dígitos).
- Separadores (C-NORM-3): hífen `-` e espaço ASCII, em qualquer posição e em qualquer número. Outros caracteres são inválidos.
- Alfabeto: dígitos ASCII `0`-`9`. O `X` do ISBN-10 não existe no ISBN-13 e é inválido.
- Tamanho: exatamente 13 depois da normalização (`isbn.R1`, DEC-115). Sem preenchimento (C-NORM-7).
- Forma canônica: 13 dígitos, sem hífens nem espaços. Exemplo: `9789295055124` (DEC-116).

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `isbn.R1` | Depois da normalização, o valor tem 13 dígitos ASCII. Um valor de 10 dígitos (ISBN-10) é inválido, por DEC-115 | all | `isbn-international` (§5, intro: só 13 dígitos desde 1º/01/2007) | consensus | read |
| `isbn.R2` | Hífen e espaço ASCII são separadores, em qualquer posição. Não têm significado no número. Qualquer outro caractere torna o valor inválido | all | C-NORM-3; `isbn-international` (§5, intro: "no lexical significance") | convention | n/a |
| `isbn.R3` | Os três primeiros dígitos são 978 ou 979, os prefixos GS1 disponíveis para o ISBN | all | `isbn-international` (§5.1) | consensus | read |
| `isbn.R4` | Dígito verificador. Os 12 primeiros dígitos são multiplicados alternadamente por 1 e 3, da esquerda para a direita. S = soma dos produtos. Dígito = (10 − S mod 10) mod 10. Se S mod 10 é 0, o dígito é 0 | getInfo, isValid | `isbn-international` (§5.5; Apêndice A1.1, passos 1 a 3 e fórmula) | consensus | read |
| `isbn.R5` | `isValid` devolve `true` quando R1 a R4 valem. Caso contrário devolve `false` | isValid | R1 a R4 | convention | n/a |
| `isbn.R6` | `format` devolve os 13 dígitos sem separadores quando R1 e R2 valem. Não confere R3 nem R4 (C-SIG-2). Não há máscara com hífen (DEC-116) | format | C-SIG-2; DEC-116 | convention | n/a |
| `isbn.R7` | `parse` devolve a forma canônica quando R1 e R2 valem. Não confere R3 nem R4 (C-SIG-2) | parse | C-NORM-6; C-SIG-2 | convention | n/a |
| `isbn.R8` | `getInfo` devolve `{canonical, prefix, checkDigit}`: `prefix` é "978" ou "979", `checkDigit` é um dígito em texto. Se R1 ou R2 ou R3 falham, levanta `invalid_input`. Se R1 a R3 valem e R4 falha, levanta `invalid_check_digit` | getInfo | R1 a R4; C-ERR-1 | convention | n/a |

Exemplo trabalhado (ISBN `978-92-95055-12-4`, o exemplo do próprio manual):

- Doze primeiros dígitos: 9 7 8 9 2 9 5 0 5 5 1 2. Pesos: 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3 (R4).
- Produtos: 9, 21, 8, 27, 2, 27, 5, 0, 5, 15, 1, 6. S = 126.
- S mod 10 = 6. Dígito = 10 − 6 = 4. O último dígito do número é 4, então R4 vale.

## Casos de borda

- `""` e `"   "`: `isValid` false; `format`, `parse` e `getInfo` levantam `invalid_input` (R1). Convenção.
- `"030640615X"` (ISBN-10 com X): inválido (R1, DEC-115). `"0306406152"` (ISBN-10 válido pela regra antiga): também inválido, pelo mesmo motivo.
- `"978030640615"` (12 dígitos) e `"97803064061577"` (14 dígitos): inválidos (R1). Sem preenchimento.
- `"978-0-306-40615-7"`: válido. O hífen pode ficar em qualquer lugar (R2).
- `"978 0306406157"` e `"9780306406157 "` (com espaço no fim): válidos. O espaço é separador, e espaços nas bordas saem no passo de trim (C-NORM-2).
- `"977-0306406157"` (prefixo 977): inválido (R3). O prefixo é diferente de 978 e de 979.
- `"9780306406158"`: dígito errado (deveria ser 7). `isValid` false (R4). `getInfo` levanta `invalid_check_digit` (R8).
- `"９７８０３０６４０６１５７"` (dígitos de largura cheia): inválido (C-NORM-4).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `978-92-95055-12-4` | isValid | true | R1-R5 | secondary | `isbn-international` (§5, exemplo) |
| `978 92 95055 12 4` | parse | `9789295055124` | R2, R7 | secondary | `isbn-international` (§5, exemplo com espaços) |
| `978-92-95055-12-4` | format | `9789295055124` | R2, R6 | secondary | `isbn-international` (§5, exemplo) |
| `9780306406157` | isValid | true | R1-R5 | derived | calculado de R4 |
| `9780306406158` | isValid | false | R4, R5 | derived | dígito deveria ser 7 |
| `9791032305690` | isValid | true | R3, R4 | derived | prefixo 979, soma 110, dígito 0 |
| `9770306406157` | isValid | false | R3 | derived | prefixo 977 |
| `0306406152` | isValid | false | R1 | derived | ISBN-10 |
| `9780306406158` | getInfo | `invalid_check_digit` | R8 | derived | dígito deveria ser 7 |
| `9780306406157` | getInfo | `{canonical: "9780306406157", prefix: "978", checkDigit: "7"}` | R8 | derived | calculado de R4 |

Propriedade (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **ISBN-10 fora do escopo** (DEC-115). Se um produto precisar ler ISBN antigos, a regra mod 11 (com X) precisa de fonte lida antes de entrar.
2. **Grupo, editor e título** não são lidos. Dependem de RangeMessage, que não está arquivado (DEC-116). `getInfo` não devolve esses campos.
3. **Novo prefixo GS1.** O manual diz que outro prefixo pode ser alocado no futuro. Se isso acontecer, R3 muda como versão menor (C-VER-2).
4. **Versão do manual.** O arquivo é a 7ª edição, com página atualizada em 2026. Se a agência publicar outra edição, a regra R4 deve ser conferida de novo.
