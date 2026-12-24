# Chave de acesso da NF-e (`nfeKey`)

> Catálogo (gerado, não editar): família `fiscal-keys` · `nfeKey.format` (official, read), `nfeKey.getInfo` (official, read), `nfeKey.isValid` (official, read), `nfeKey.parse` (official, read)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A chave de acesso identifica um documento fiscal eletrônico: NF-e, NFC-e e os outros documentos que os ambientes de autorização do ENCAT compartilham (CT-e, MDF-e e outros). Tem 44 caracteres: um corpo de 43 caracteres e um dígito verificador. A partir de julho de 2026, os 12 primeiros caracteres da raiz do CNPJ do emitente podem ser letras (CNPJ alfanumérico, NT Conjunta 2025.001). Os dois dígitos verificadores do CNPJ continuam numéricos. Um CPF do emitente ainda é aceito nessas posições. O dígito verificador da chave é sempre numérico.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `nfe-ntcj-2025-001` | Nota Técnica Conjunta 2025.001 (CNPJ alfanumérico em DF-e), versão 1.00, de 25 de abril de 2025 | 1 | §4 (campos CNPJ), §5 (leiaute da chave e dígito verificador), Anexo I (CNPJ, JavaScript), Anexo II (chave, VB.NET) | read | Corpo inteiro lido no texto do PDF arquivado (`nfe-ntcj-2025-001.txt`). Sua regex do §4 e a regex do §5 são a regra de alfabeto. As letras I, O, U, Q e F têm exclusão pedida, e a nota diz que isso não está confirmado (ponto em aberto 1) |
| `nfe-nt-2025-002` | NT 2025.002-RTC (ajustes NF-e / NFC-e, reforma tributária) | 1 | §5 "Padrões" e regras de validação BB05-60 a BB05-160 (`refDFeAnt`) | cited | Lida só nas regras BB05, por busca. A cópia arquivada é a versão 1.51 (julho de 2026), enquanto o título em `sources.json` e em `dr-a16` diz 1.61. Suas regras de chave valem só para chave referenciada em compra governamental, e não são adotadas aqui (ponto em aberto 2) |
| `dr-a16` | Compilação secundária de pesquisa (dez. 2026), seção A16 (chaves NF-e e NFS-e) | 2 | Seção A16 | read | Usada para conferir os exemplos. O exemplo de NFS-e dela está errado e não é usado (ver `nfseKey`). Consenso de Tier 2. Conferida por consistência interna, não como autoridade |

O que as fontes resolvem: o leiaute de 44 campos, o alfabeto por posição e o dígito verificador módulo 11 estão todos na NT Conjunta, que lemos. Nada deste documento se apoia só na compilação secundária.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `nfeKey.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `nfeKey.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `nfeKey.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `nfeKey.getInfo` | inspect | `(value: string) -> record<NfeKeyInfo>` com `NfeKeyInfo = { uf: string, yearMonth: string, issuer: string, model: string, series: string, number: string, emissionType: string, numericCode: string, checkDigit: string }` | nenhuma | `invalid_input`, `invalid_check_digit` |

## Normalização

- Valem C-NORM-1, C-NORM-4, C-NORM-5, C-NORM-6 e C-NORM-7.
- Separadores (C-NORM-3): só espaço ASCII.
- Caixa (C-NORM-5): letras ASCII `a`-`z` viram `A`-`Z` num passo só. Letras são permitidas só nas posições 7 a 18 (R4).
- Tamanho: exatamente 44 após a normalização. Sem preenchimento.
- Forma canônica: 44 caracteres, maiúsculas, sem espaços, por exemplo `35260747300005000101550010000000011000000013`.
- Máscara de exibição: grupos de quatro caracteres separados por um espaço, por exemplo `3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `nfeKey.R1` | Depois da normalização o valor tem exatamente 44 caracteres | all | `nfe-ntcj-2025-001` §5 (44 posições); C-NORM-7 | official | read |
| `nfeKey.R2` | O único separador é o espaço ASCII. Qualquer outro caractere torna o valor inválido | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `nfeKey.R3` | Letras ASCII viram maiúsculas antes de qualquer outra verificação | all | C-NORM-5 | convention | n/a |
| `nfeKey.R4` | As posições 1-6 e 19-44 são dígitos ASCII. As posições 7-18 (os 12 primeiros caracteres do CNPJ do emitente, sem os 2 dígitos verificadores) são `A`-`Z` ou `0`-`9` ASCII. Regex do leiaute `[0-9]{6}[A-Z0-9]{12}[0-9]{26}` | all | `nfe-ntcj-2025-001` §4 (regex do CNPJ `[A-Z0-9]{12}[0-9]{2}`) e §5 (regex da chave) | official | read |
| `nfeKey.R5` | Dígito verificador: tome as posições 1-43; troque cada caractere pelo código ASCII menos 48 (`0`-`9` dão 0-9, `A` dá 17, `B` dá 18, e assim por diante); multiplique a partir da posição mais à direita pelos pesos 2, 3, … 9, e recomece em 2; s = Σ; r = s mod 11; dv = 0 se r < 2, senão 11 − r. A posição 44 tem de ser igual a dv | isValid, getInfo | `nfe-ntcj-2025-001` §5 "Cálculo do DV da Chave de Acesso"; Anexo II | official | read |
| `nfeKey.R6` | Campos por posição: uf 1-2 (cUF); yearMonth 3-6 (AAMM); issuer 7-20 (CNPJ, ou CPF em alguns documentos); model 21-22; series 23-25; number 26-34; emissionType 35; numericCode 36-43; checkDigit 44 | getInfo | `nfe-ntcj-2025-001` §5 (tabela dos 44 campos) | official | read |
| `nfeKey.R7` | `yearMonth` lê AAMM como ano `20AA` e mês `MM`, então `2607` dá `2026-07` | getInfo | convenção (BB05-90 compara os dois dígitos com 06 e o ano corrente, `nfe-nt-2025-002`) | convention | n/a |
| `nfeKey.R8` | `format` agrupa os 44 caracteres de quatro em quatro, separados por um espaço | format | convenção (exibição) | convention | n/a |
| `nfeKey.R9` | `parse` devolve a forma canônica de um valor que satisfaz R1 a R4 | parse | C-NORM-6 | convention | n/a |

Tabela de restos para R5 (nenhum padrão é presumido):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dv | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Exemplo trabalhado (`35260747300005000101550010000000011000000013`, chave inventada; o Anexo II da NT traz o algoritmo, mas nenhuma chave de exemplo):

- As posições 1-43 são os primeiros 43 caracteres. Os pesos a partir da direita são 2, 3, 4, 5, 6, 7, 8, 9, 2, … A soma é s = 338. r = 338 mod 11 = 8. dv = 11 − 8 = 3. A posição 44 é `3`: válido.

Exemplo com raiz de CNPJ alfanumérica (`35260712ABC34501DE35550010000000011100000008`, emitente `12ABC34501DE35`): letras contam como código ASCII menos 48, então `A` = 17, `B` = 18, `C` = 19. Os primeiros 43 caracteres dão s = 696. r = 696 mod 11 = 3, dv = 11 − 3 = 8. A posição 44 é `8`: válido.

## Casos de borda

- `""` e `"   "`: `isValid` false; `format`, `parse` e `getInfo` geram `invalid_input` (R1). Convenção.
- `"3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013"` (com espaços): válido. Normaliza para a forma de 44 caracteres (R2, R5).
- `"3526074730000500010155001000000001100000001"` (43 caracteres): inválido (R1).
- `"35260747300005000101550010000000011000000014"`: dígito verificador 4, não 3. `isValid` false (R5). `getInfo` gera `invalid_check_digit`.
- `"35260712abc34501de35550010000000011100000008"` (letras minúsculas no emitente): válido depois de R3 pôr em maiúsculas (R4).
- Letra numa posição de dígito, por exemplo a posição 1 (`"A5260747300005..."`): inválido (R4). Convenção.
- CPF do emitente, `35260700060000000060550010000000011100000309`: válido (R4, R5). O CPF ocupa 14 posições com zeros à esquerda.
- Letras I, O, U, Q e F nas posições 7 a 18: aceitas por R4, que segue a regex da NT. A NT pede a exclusão delas, ainda não confirmada (ponto em aberto 1).
- Dígitos de largura cheia ou arábico-indianos: inválidos (C-NORM-4).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `35260747300005000101550010000000011000000013` | isValid | true | R1, R4, R5 | derived | `nfe-ntcj-2025-001` Anexo II, só o algoritmo (s = 338, r = 8, dv = 3); chave inventada, também na cópia de `dr-a16` |
| `35260747300005000101550010000000011000000013` | getInfo | `{uf: "35", yearMonth: "2026-07", issuer: "47300005000101", model: "55", series: "001", number: "000000001", emissionType: "1", numericCode: "00000001", checkDigit: "3"}` | R6, R7 | derived | leiaute de `nfe-ntcj-2025-001` §5 |
| `35260747300005000101550010000000011000000014` | isValid | false | R5 | derived | dígito verificador esperado 3 |
| `35260712ABC34501DE35550010000000011100000008` | isValid | true | R4, R5 | derived | raiz de CNPJ alfanumérica, calculada com Anexo I e Anexo II |
| `35260712ABC34501DE35550010000000011100000008` | getInfo | `{uf: "35", yearMonth: "2026-07", issuer: "12ABC34501DE35", model: "55", series: "001", number: "000000001", emissionType: "1", numericCode: "10000000", checkDigit: "8"}` | R4, R6 | derived | leiaute de `nfe-ntcj-2025-001` §5 |
| `35260700060000000060550010000000011100000309` | isValid | true | R4, R5 | derived | CPF nas posições do emitente |
| `3526074730000500010155001000000001100000001` | isValid | false | R1 | convention | 43 caracteres |
| `35260747300005000101550010000000011000000013` | format | `3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013` | R8 | convention | exibição |
| `3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013` | parse | `35260747300005000101550010000000011000000013` | R9 | convention | C-NORM-6 |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **Letras I, O, U, Q e F (DEC-102).** A NT pede que essas letras sejam excluídas do CNPJ alfanumérico e diz que o pedido precisa ser confirmado. Os documentos seguem a regex da NT, que aceita `A`-`Z`. Até o ENCAT e a Receita confirmarem, uma chave com uma dessas letras é válida aqui. Quem decide é Pietro ou a resposta do ENCAT.
2. **Conferências estruturais da NT 2025.002 (DEC-103).** As regras BB05-80 a BB05-130 dão conferências para uma chave referenciada: código de UF válido, ano não antes de 06 nem depois do ano corrente, mês de 01 a 12, dígitos de CNPJ ou CPF conforme a série (série 0-909 CNPJ, 910-969 CPF), número diferente de zero. Valem para `refDFeAnt` em compra governamental. Não são aplicadas no `isValid` da v1.0. Também falta uma tabela de UF, que ainda não está nas fontes.
3. **Dígitos verificadores do CNPJ na chave.** As posições 19-20 não são conferidas por `nfeKey` (o domínio `cnpj` cuida dessa regra).
4. **Versão da NT 2025.002.** A cópia arquivada é a versão 1.51, julho de 2026. O título em `sources.json` e em `dr-a16` diz 1.61. Qual vale precisa ser confirmado antes de a fonte `nfe-nt-2025-002` ser marcada como `read`.
5. **Modelos.** A conferência é a mesma para qualquer valor de `mod`. Os documentos não conferem se `model` é 55, 65 ou outro valor da lista do ENCAT (não lida).
