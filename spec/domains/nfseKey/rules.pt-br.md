# Chave de acesso da NFS-e (`nfseKey`)

> Catálogo (gerado, não editar): família `fiscal-keys` · `nfseKey.getInfo` (consensus, cited, ainda sem contrato), `nfseKey.isValid` (consensus, cited, ainda sem contrato), `nfseKey.parse` (consensus, cited, ainda sem contrato)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

A chave de acesso de uma NFS-e (nota fiscal de serviço eletrônica) do Padrão Nacional tem 50 caracteres. É o identificador (`id`) da NFS-e, com 53 posições, sem o prefixo `NFS` (NT 009/2026 §2.17). A chave traz o código do município, o ambiente, o identificador federal do emitente (um CPF ou um CNPJ, que pode ser alfanumérico a partir de julho de 2026), o número da NFS-e, o ano e o mês de emissão, a série da DPS (a declaração de prestação de serviço de que a NFS-e é emitida), um código aleatório e um dígito verificador. Desde a NT 009/2026 v1.02, o código aleatório tem 4 caracteres e pode ter letra, e a série da DPS ocupa as 5 posições antes dele.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `nfse-nt-009-2026` | NFS-e Nacional, NT 009/2026 v1.02 (atualização de leiaute, reforma tributária) | 1 | §2.1 (campos CNPJ, tipo C), §2.17 (formação do `id`, 53 posições) | read | Lida no texto arquivado (`nfse-nt-009-2026.txt`), seções 2.1 e 2.17. O leiaute da chave vem daqui. O texto não traz o algoritmo do dígito verificador (não há módulo 11 nele) |
| `nfse-nt-008-2026` | NFS-e Nacional, NT 008/2026 v1.02 (DANFSe) | 1 | §2.1.1 (Chave de Acesso, 50 dígitos), tabela de campos "CHAVE DE ACESSO DA NFS-E" | cited | Diz que a chave é o `id` sem o prefixo `NFS`, 50 posições. Não lida por inteiro: citada só nessa afirmação |
| `dr-a16` | Compilação secundária de pesquisa (dez. 2026), seção A16 (chaves NF-e e NFS-e) | 2 | Seção A16, parágrafo da NFS-e | read | O método do dígito verificador (módulo 11, código ASCII menos 48, pesos 2 a 9 pela direita) e um exemplo trabalhado, que a própria compilação marca como errado. Consenso de Tier 2. Conferida por consistência interna, não como autoridade |

O que as fontes **não** resolvem: o algoritmo do dígito verificador da chave da NFS-e não está na NT 008 nem na NT 009. Vem de `dr-a16`, que aplica o método da NF-e (`nfeKey`). O manual da NFS-e que o traria não foi arquivado. Os tipos dos campos, exceto o código aleatório e o CNPJ, não estão no texto que lemos (pontos em aberto 2 e 3).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `nfseKey.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `nfseKey.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `nfseKey.getInfo` | inspect | `(value: string) -> record<NfseKeyInfo>` com `NfseKeyInfo = { municipalityCode: string, environment: string, federalIdKind: string, federalId: string, number: string, yearMonth: string, series: string, randomCode: string, checkDigit: string }` | nenhuma | `invalid_input`, `invalid_check_digit` |

## Normalização

- Valem C-NORM-1, C-NORM-4, C-NORM-5, C-NORM-6 e C-NORM-7.
- Separadores (C-NORM-3): só espaço ASCII.
- Caixa (C-NORM-5): letras ASCII `a`-`z` viram `A`-`Z` num passo só. Letras são permitidas só onde R5, R6 e R7 dizem.
- Tamanho: exatamente 50 após a normalização. Sem preenchimento. O prefixo `NFS` não faz parte da chave e não é aceito.
- Forma canônica: 50 caracteres, maiúsculas, sem espaços.
- Sem máscara de exibição na v1.0 (não há função `format`).

## Leiaute

| Posições | Campo (`getInfo`) | Conteúdo | Fonte |
|---|---|---|---|
| 1-7 | municipalityCode | código IBGE do município (cMun), 7 dígitos | `nfse-nt-009-2026` §2.17 |
| 8 | environment | ambGer, 1 dígito | `nfse-nt-009-2026` §2.17 |
| 9 | federalIdKind | tpInsc: `1` CPF, `2` CNPJ | `dr-a16` (citada) |
| 10-23 | federalId | inscFed, 14 caracteres: um CPF completado com `000` à esquerda, ou um CNPJ (alfanumérico a partir de julho de 2026) | `nfse-nt-009-2026` §2.1, §2.17 |
| 24-36 | number | nNFSe, 13 dígitos | `nfse-nt-009-2026` §2.17 |
| 37-40 | yearMonth | AAMM da emissão | `nfse-nt-009-2026` §2.17 |
| 41-45 | series | série da DPS, 5 caracteres | `nfse-nt-009-2026` §2.17 |
| 46-49 | randomCode | código aleatório, 4 caracteres, letras permitidas | `nfse-nt-009-2026` §2.17 |
| 50 | checkDigit | DV, módulo 11 | `dr-a16` (citada) |

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `nfseKey.R1` | Depois da normalização o valor tem exatamente 50 caracteres: o `id` da NFS-e de 53 posições sem o prefixo `NFS` | all | `nfse-nt-009-2026` §2.17 (53 posições com `NFS`); `nfse-nt-008-2026` §2.1.1 (citada) | official | read |
| `nfseKey.R2` | O único separador é o espaço ASCII. Qualquer outro caractere torna o valor inválido | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `nfseKey.R3` | Letras ASCII viram maiúsculas antes de qualquer outra verificação | all | C-NORM-5 | convention | n/a |
| `nfseKey.R4` | As posições 1-9, 24-40 e 50 são dígitos ASCII. Os tipos desses campos não estão no texto lido (ponto em aberto 2) | all | convenção; ponto em aberto 2 | convention | n/a |
| `nfseKey.R5` | Identificador federal: a posição 9 é `1` (CPF) ou `2` (CNPJ), e qualquer outro valor é inválido. Se `1`, as posições 10-12 são `000` e as posições 13-23 são dígitos. Se `2`, as posições 10-21 são `A`-`Z` ou `0`-`9` e as posições 22-23 são dígitos | isValid, parse, getInfo | `nfse-nt-009-2026` §2.1 (CNPJ como tipo C) e §2.17 (CPF completado com `000`), ambas lidas; `nfe-ntcj-2025-001` §4 (dois últimos dígitos do CNPJ numéricos); `dr-a16` (valores de tpInsc, citada) | consensus | cited |
| `nfseKey.R6` | As posições 46-49 (código aleatório) são `A`-`Z` ou `0`-`9` ASCII | all | `nfse-nt-009-2026` §2.17 (código aleatório "permitida a utilização de caracteres alfanuméricos") | official | read |
| `nfseKey.R7` | As posições 41-45 (série da DPS) são `A`-`Z` ou `0`-`9` ASCII. Aceitam-se letras porque o tipo não está no texto lido (ponto em aberto 2). Por isso uma chave de antes da NT 009 v1.02 (código aleatório de 9 dígitos em 41-49) é aceita | all | convenção; ponto em aberto 2 | convention | n/a |
| `nfseKey.R8` | Dígito verificador: tome as posições 1-49; troque cada caractere pelo código ASCII menos 48; multiplique a partir da posição mais à direita pelos pesos 2, 3, … 9, e recomece em 2; s = Σ; r = s mod 11; dv = 0 se r < 2, senão 11 − r. A posição 50 tem de ser igual a dv | isValid, getInfo | `dr-a16` (A16, parágrafo da NFS-e, citada); mesmo método de `nfe-ntcj-2025-001` Anexo II (lido) para chaves de NF-e | consensus | cited |
| `nfseKey.R9` | `getInfo` devolve os campos da tabela de leiaute, com `yearMonth` como `YYYY-MM` | getInfo | `nfse-nt-009-2026` §2.17 | official | read |
| `nfseKey.R10` | `yearMonth` lê AAMM como ano `20AA` e mês `MM` | getInfo | convenção | convention | n/a |
| `nfseKey.R11` | `parse` devolve a forma canônica de um valor que satisfaz R1 a R7 | parse | C-NORM-6 | convention | n/a |

Tabela de restos para R8 (nenhum padrão é presumido):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dv | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Exemplo trabalhado (`35503082299999999000191000000000012326100000045674`, de `dr-a16`, conferido por nós):

- As posições 1-49 dão s = 766. r = 766 mod 11 = 7. dv = 11 − 7 = 4. A posição 50 é `4`: válido.
- O exemplo do guia `31062001251235800000112230000000173023019580208160` é outra chave. As posições 1-49 dão s = 554, r = 4, dv = 7. O guia diz 0. O exemplo está errado, e é rejeitado aqui (ver Casos de borda).

## Casos de borda

- `""` e `"   "`: `isValid` false; `parse` e `getInfo` geram `invalid_input` (R1). Convenção.
- O `id` com o prefixo, `NFS35503082299999999000191000000000012326100000045674` (53 caracteres): inválido (R1). A chave não tem o prefixo.
- Chave de 49 ou 51 caracteres: inválida (R1). Sem preenchimento, sem corte.
- `"35503082299999999000191000000000012326100000045674"` (válida, ver Exemplos).
- CPF do emitente `355030821000529982247250000000000001260700001A1B22` (posição 9 `1`, posições 10-12 `000`): válido (R5, R8).
- CPF do emitente sem os zeros, `355030821123529982247250000000000001260700001A1B20` (posições 10-12 diferentes de `000`; dígito 0 está correto): inválido (R5).
- CNPJ do emitente com letras, `35503082212ABC34501DE350000000000001260700001A1B23` (posições 10-23 `12ABC34501DE35`, letras nas 10-21, dígitos nas 22-23): válido (R5, R6, R8).
- Letra nas posições 1-9 ou 24-40, por exemplo `A5503082...`: inválido (R4). Convenção.
- Posição 9 igual a `3`: inválida (R5). Só `1` e `2` são tipos de identificador federal (dr-a16).
- Código aleatório em minúsculas, `...A1b2...`: passado para maiúsculas e aceito (R3, R6).
- Uma letra no bloco da série, `...2610A0001...`: aceita (R7), pendente no ponto em aberto 2.
- `31062001251235800000112230000000173023019580208160` (o exemplo do guia): 50 caracteres, mas o dígito verificador está errado. `isValid` false (R8). `getInfo` gera `invalid_check_digit`.
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `35503082299999999000191000000000012326100000045674` | isValid | true | R1, R5, R6, R8 | secondary | `dr-a16` (A16, s = 766, dv = 4), conferido por nós |
| `35503082299999999000191000000000012326100000045674` | getInfo | `{municipalityCode: "3550308", environment: "2", federalIdKind: "2", federalId: "99999999000191", number: "0000000000123", yearMonth: "2026-10", series: "00000", randomCode: "4567", checkDigit: "4"}` | R9, R10 | secondary | leiaute de `nfse-nt-009-2026` §2.17 |
| `35503082212ABC34501DE350000000000001260700001A1B23` | isValid | true | R5, R6, R8 | derived | CNPJ do emitente com letras, calculado com R8 |
| `35503082212ABC34501DE350000000000001260700001A1B23` | getInfo | `{municipalityCode: "3550308", environment: "2", federalIdKind: "2", federalId: "12ABC34501DE35", number: "0000000000001", yearMonth: "2026-07", series: "00001", randomCode: "A1B2", checkDigit: "3"}` | R9, R10 | derived | leiaute de `nfse-nt-009-2026` §2.17 |
| `355030821000529982247250000000000001260700001A1B22` | isValid | true | R5, R8 | derived | CPF do emitente, calculado com R8 |
| `31062001251235800000112230000000173023019580208160` | isValid | false | R8 | derived | um guia o dá como válido; o dígito verificador é 7, não 0 |
| `NFS35503082299999999000191000000000012326100000045674` | isValid | false | R1 | convention | 53 caracteres |
| `35503082299999999000191000000000012326100000045674` | parse | mesma string | R11 | convention | C-NORM-6 |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `isValid(parse(x)) == isValid(x)`.

## Pontos em aberto

1. **Dígito verificador fora de texto lido da NFS-e (DEC-60).** R8 vem só de `dr-a16`. A NT 008 e a NT 009 dão o leiaute e nenhum algoritmo. O manual da NFS-e que o traria não foi arquivado. Até ser lido, `isValid`, `getInfo` e o dígito verificador são `consensus`, e não se reivindica o rótulo `official`. O exemplo do guia que dá 7 em vez de 0 é um vetor errado conhecido e não deve ser usado.
2. **Tipos dos outros campos (R4, R7).** O texto lido só diz que o código aleatório é alfanumérico. Os tipos das posições 1-9, 24-40 e da série (41-45) são assumidos como dígitos ou letras, por convenção. Ler a tabela de leiaute da NFS-e (não arquivada) resolveria, e R4 e R7 ficariam mais estritos.
3. **Valores de tpInsc e ambGer (R5).** Os valores `1` e `2` de tpInsc vêm de `dr-a16`. O ambiente (posição 8) é conferido só como dígito. `dr-a16` dá `1` para município e `2` para o Sefin nacional, e a NT 009 menciona `ambGer` = 2 em uma nota que lemos. O conjunto de valores não é adotado como regra até a tabela de leiaute ser lida.
4. **Código do município.** As posições 1-7 não são conferidas contra a tabela IBGE de municípios (`data.municipalities`). Conferir seria uma regra nova.
5. **Mês.** O mês do AAMM não é conferido como 01 a 12. Nenhuma fonte de NFS-e que lemos diz essa regra (a regra BB05-100 da NF-e vale para chaves de NF-e, `nfeKey`).
6. **NT 008 não lida por inteiro.** Está citada só para a afirmação de 50 posições (R1). Deve ser lida antes do PR de implementação de `nfseKey`.
