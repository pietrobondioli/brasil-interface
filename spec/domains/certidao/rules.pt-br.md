# Certidão: Código Nacional de Matrícula (`certidao`)

> Catálogo (gerado, não editar): família `legal-and-registries` · `certidao.format` (official, read), `certidao.getInfo` (consensus, cited), `certidao.isValid` (em espera, DEC-60), `certidao.parse` (official, read)
>
> O texto em PT-BR é normativo (C-DOC-1). Este arquivo deve ter os mesmos ids de regra de `rules.en.md`.

## O que é

O Código Nacional de Matrícula (CNM) é a numeração nacional única de uma matrícula de imóvel no registro de imóveis. Ele é impresso em cada folha da matrícula e nas certidões emitidas a partir dela. Tem 16 dígitos em quatro campos, `CCCCCC.L.NNNNNNN-DD`: o código da serventia (CNS), o livro (2 = Registro Geral, 3 = Registro Auxiliar), o número de ordem da matrícula e dois dígitos verificadores. Este documento cobre só esse CNM. A matrícula notarial (24 dígitos) e o número de protocolo (NNP) são outros identificadores e não são cobertos (ponto em aberto 3).

## Fontes

| Id | Fonte | Tier | Localizador | Status | Notas |
|---|---|---|---|---|---|
| `cnj-provimento-certidoes` | CNJ, Código Nacional de Normas da Corregedoria Nacional, Foro Extrajudicial (CNN/CN/CNJ-Extra), Provimento 149/2023, com alterações (texto marcado "Alterado") | 1 | Arts. 330 (estrutura do CNM, §§ 1 e 2), 331-333 (inserção, reutilização, PGV-CNM) | read | O texto arquivado é o código consolidado com as alterações até o Provimento 242, de 21/07/2026. O art. 330 dá a estrutura, o tamanho dos campos, os dígitos do livro e os dígitos verificadores (`Módulo 97 Base 10, conforme Norma ISO 7064:2003`). Não escreve a fórmula por extenso. |
| `iso-7064` | ISO 7064:2003, MOD 97-10 | 2 | Dígitos verificadores MOD 97-10 | cited | Citada pelo art. 330 §2 para os dígitos verificadores. Não foi lida. A fórmula de R4 é a padrão, mas não foi conferida com o texto da ISO. |
| `lei-6015-1973` | Lei 6.015/1973, art. 235-A e art. 176 §1 item 1 | 1 | Art. 235-A (CNM); art. 176 (número de ordem) | cited | Citada pelo art. 330. Não foi lida e não está em `spec/evidence`. |

O que as fontes **não** resolvem: a fórmula dos dígitos verificadores por extenso (R4 se apoia no nome da ISO), se o código tem de bater com uma matrícula viva (o serviço de validação PGV-CNM do art. 333 é online e fica fora desta biblioteca) e qual ato do CNJ vale para os Provimentos mais antigos (ponto em aberto 2).

Citações erradas, não readicionar: nenhuma. A nota do catálogo dizia que não se achou texto de dígito verificador. O art. 330 §2 nomeia o algoritmo, então essa nota está desatualizada (ver DEC-2 em `spec/DECISIONS.md`).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `certidao.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `certidao.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `certidao.getInfo` | inspect | `(value: string) -> record<CertidaoInfo>`, onde `CertidaoInfo = { cns: string, book: string, number: string, checkDigits: string }` (nomes dos campos são nossos) | nenhuma | `invalid_input` (forma); `invalid_check_digit` (R4) |
| `certidao.isValid` | predicado · **em espera** | não escrita (DEC-2) | - | - |

## Normalização

- Trim (C-NORM-2). Depois, o valor é ou os 16 dígitos seguidos, ou a forma com máscara `CCCCCC.L.NNNNNNN-DD`, com os separadores só nessas posições (R2).
- Alfabeto: dígitos ASCII `0`-`9` (C-NORM-4). Sem letras.
- Tamanho: exatamente 16 dígitos depois da normalização (R1). Sem preenchimento (C-NORM-7).
- Forma canônica: 16 dígitos, `1234562000000188`.
- Máscara de exibição: `CCCCCC.L.NNNNNNN-DD` (R6).

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localizador) | Proveniência | Status |
|---|---|---|---|---|---|
| `certidao.R1` | Depois da normalização, o valor tem 16 dígitos ASCII em quatro campos: CCCCCC (6), L (1), NNNNNNN (7), DD (2) | todas | `cnj-provimento-certidoes` art. 330 (caput, "16 (dezesseis) dígitos, em quatro campos") | official | read |
| `certidao.R2` | A forma com máscara tem `.` após o 6º dígito, `.` após o 7º e `-` antes dos dois últimos. Esses são os únicos separadores aceitos, e só nessas posições. Qualquer outro separador, ou um separador em outro lugar, torna o valor inválido (DEC-292) | todas | `cnj-provimento-certidoes` art. 330, estrutura `CCCCCC.L.NNNNNNN-DD`; DEC-292 (exceção a C-NORM-3, DEC-155) | official | read |
| `certidao.R3` | L (o livro) é `2` (Livro 2, Registro Geral) ou `3` (Livro 3, Registro Auxiliar). Qualquer outro dígito torna o valor inválido | todas | `cnj-provimento-certidoes` art. 330, II | official | read |
| `certidao.R4` | Dígitos verificadores DD = 98 − ((N × 100) mod 97), em que N é o número de 14 dígitos CCCCCC L NNNNNNN como inteiro. O resultado vai de 02 a 98, com dois dígitos. DD é exatamente esse valor: 01 é inválido, mesmo quando o número de 16 dígitos dá resto 1 na divisão por 97 (DEC-293) | isValid (hold), getInfo | `cnj-provimento-certidoes` art. 330 §2 (nomeia "Módulo 97 Base 10, conforme Norma ISO 7064:2003"); a fórmula é o MOD 97-10 padrão de `iso-7064`, não lida | consensus | cited |
| `certidao.R5` | NNNNNNN tem exatamente 7 dígitos. Número menor não é preenchido por `format`, `parse` nem `getInfo` (C-NORM-7). O preenchimento do art. 330 §1 serve para montar o código a partir do número de ordem, não para ler | format, parse, getInfo | `cnj-provimento-certidoes` art. 330 §1; C-NORM-7 | official | read |
| `certidao.R6` | `format` devolve `CCCCCC.L.NNNNNNN-DD` para um valor que cumpre R1, R2 e R3. Não confere R4 (C-SIG-2). Qualquer outro valor levanta `invalid_input` | format | `cnj-provimento-certidoes` art. 330; C-SIG-2; C-SIG-4 | official | read |
| `certidao.R7` | `parse` devolve os 16 dígitos sem máscara para um valor que cumpre R1, R2 e R3. Não confere R4 (C-SIG-2). Qualquer outro valor levanta `invalid_input` | parse | C-SIG-2; C-SIG-4 | convention | - |
| `certidao.R8` | `getInfo` devolve `{ cns, book, number, checkDigits }` como texto, os quatro campos de R1. Precisa de um valor que cumpra R1-R4 (C-SIG-6). Valor que falha R1-R3 levanta `invalid_input`; o que falha R4 levanta `invalid_check_digit` | getInfo | `cnj-provimento-certidoes` art. 330; C-SIG-6; C-ERR-1 | convention | - |
| `certidao.R9` | Um CNM que passa R1-R4 não é conferido com nenhum registro. Se a matrícula existe, está ativa ou pertence à certidão não é questão desta biblioteca (o PGV-CNM, art. 333, é online) | todas | `cnj-provimento-certidoes` art. 333 (PGV-CNM, serviço online) | convention | - |

Exemplo trabalhado (R4), CNM com CNS `123456`, livro `2`, número `0000001`:

- O número de 14 dígitos N é `12345620000001`.
- N × 100 = 1234562000000100. O resto dele na divisão por 97 é 10.
- DD = 98 − 10 = 88. O código completo é `123456.2.0000001-88`.
- Conferência: 1234562000000188 mod 97 = 1, como manda o padrão.

## Casos de borda

- `""` e `"   "`: `format`, `parse` e `getInfo` levantam `invalid_input` (R1). Convenção.
- `"1234562000000188"` (sem máscara): forma válida. `parse` devolve o mesmo valor. `format` devolve `123456.2.0000001-88`.
- `"123456.2.0000001-88"` (com máscara): forma válida (R2). Mesmo resultado da forma sem máscara.
- `"123456.2.000001-88"` (número de 6 dígitos): inválido (R1, R5). Sem preenchimento (C-NORM-7).
- `"123456.4.0000001-88"` (livro 4): inválido (R3).
- `"123456.2.0000001-87"`: forma válida; `getInfo` levanta `invalid_check_digit` (R4).
- `"970000.2.0000042-01"`: `getInfo` levanta `invalid_check_digit` (R4). O resto é 0, e a fórmula dá 98, não 01 (DEC-293). `"970000.2.0000042-98"` é válido.
- `"123456/2/0000001-88"` ou `"123456.2.0000001 88"`: inválidos (R2). Convenção.
- Letras ou dígitos de largura total: inválidos (R1, C-NORM-4).
- Valor com mais de 256 caracteres: `format`, `parse` e `getInfo` levantam `invalid_input` (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `123456.2.0000001-88` | getInfo | `{ cns: "123456", book: "2", number: "0000001", checkDigits: "88" }` | R1-R4, R8 | derived | exemplo trabalhado (R4) |
| `1234562000000188` | parse | `1234562000000188` | R1, R7 | derived | forma sem máscara |
| `1234562000000188` | format | `123456.2.0000001-88` | R1, R2, R6 | derived | máscara do art. 330 |
| `123456.2.0000001-87` | getInfo | erro `invalid_check_digit` | R4, R8 | derived | DD tem de ser 88 |
| `123456.4.0000001-88` | format | erro `invalid_input` | R3, R6 | derived | livro 4 não é 2 nem 3 |
| `123456.2.000001-88` | format | erro `invalid_input` | R5, R6 | derived | número de 6 dígitos |

Os exemplos são derivados de R1-R5 e R8. Nenhum CNM de registro real é usado (C-SIG-5).

## Pontos em aberto

1. **A fórmula dos dígitos verificadores é `cited`, não `read`.** O texto da ISO 7064 não está na evidência. Até ser lido (ou a especificação do PGV-CNM da ONR ser lida), R4 é `consensus` e `cited`, e não pode ser `official`. Quando for lido, R4 pode subir, e `isValid` pode ser considerado para sair do hold (DEC-2).
2. **Qual ato do CNJ vale.** O texto arquivado é o Provimento 149/2023 consolidado, marcado "Alterado". A nota do catálogo também cita os Provimentos 2/2009 e 3/2009 para a mesma matéria. A situação deles é não confirmada. Até resolver, este documento segue o texto consolidado.
3. **Escopo.** A matrícula notarial eletrônica (MNE, 24 dígitos, `CCCCCC.AAAA.MM.DD.NNNNNNNN-DD`, art. 295 §1) e o número de protocolo (NNP, `AAAAMMDD.NNNNNNNN-VV`, Provimento 242) também usam os dígitos ISO 7064 Mod 97. Não são escritos aqui.
4. **`isValid` continua em hold (DEC-2).** O pedido mantém os holds fora desta mudança. Com R4 escrita, o motivo do hold ("texto do dígito verificador não encontrado") está desatualizado. A decisão de liberar `isValid` cabe a uma mudança posterior.
5. **Nomes dos campos de `getInfo`.** `cns`, `book`, `number` e `checkDigits` são nomes desta biblioteca. As fontes dão os campos só por extenso. Mantidos (DEC-294).
