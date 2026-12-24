# Número Único de Processo CNJ (`legalProcess`)

> Catálogo (gerado, não editar): família `legal-and-registries` · `legalProcess.format` (consensus, cited), `legalProcess.generate` (consensus, cited), `legalProcess.getInfo` (consensus, cited), `legalProcess.isValid` (consensus, cited), `legalProcess.parse` (consensus, cited)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O Número Único de Processos Judiciais (CNJ) identifica um processo judicial no Brasil. Tem 20 dígitos no formato `NNNNNNN-DD.AAAA.J.TR.OOOO`: número sequencial (7 dígitos), dois dígitos verificadores (DD), ano (4), segmento do Poder Judiciário (J, 1 dígito), código do tribunal (TR, 2 dígitos) e unidade de origem (OOOO, 4 dígitos). A Resolução CNJ 65/2008 define o formato e os dígitos verificadores (art. 1º, §2º).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `res-cnj-65-2008` | Resolução CNJ 65/2008 | 1 | art. 1º §2º; Anexo VIII | read | Módulo 97, base 10, ISO 7064 e a posição do DD estão verificados no texto. A fórmula exata e a tabela de segmentos vêm de `dr-a19`. Os exemplos dos anexos falham na conferência: não são vetores. |
| `dr-a19` | Compilação de pesquisa secundária (dez. 2026), seção A19 | 2 | seção A19 | read | Traz a fórmula, a tabela de segmentos (J, TR, OOOO), a lista de UF para TR e três números de exemplo (sequencial trocado neste repositório). A tabela de segmentos cita anexos de Tier 1 (referências 122-128), que não conferimos. A referência 17 não tem URL. |
| `cnj-res-477-2022` | Resolução CNJ 477/2022 (altera a Res. 65/2008) | 1 | ementa | read | Altera a CNJ 65/2008 (ementa conferida). Texto sobre dígito verificador não lido. |

O que as fontes **não** resolvem: `dr-a19` diz também que a Resolução CNJ 223/2016 altera a 65/2008. Nenhum dos dois textos de alteração sobre o §2 foi lido, então "§2 sem mudança" não está confirmado (ponto em aberto 6).

Errado, não usar: a validação "== 117" de `dr-a19` (parágrafo do §2). Um resto de mod 97 vai no máximo até 96, então o teste é `== 1`. Os exemplos dos anexos (por exemplo `0000100-15.2008.4.03.0000`) falham na conferência e não podem ser vetores de teste (DEC-64).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `legalProcess.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `legalProcess.format` | format | `(value: string) -> string` | nenhuma informada | `invalid_input` |
| `legalProcess.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (só opção ruim) |
| `legalProcess.parse` | parse | `(value: string) -> string` | nenhuma informada | `invalid_input` (R10) |
| `legalProcess.getInfo` | inspect | `(value: string) -> Record` | nenhuma informada | `invalid_input` (R12), `invalid_check_digit` (R12). Registro `{sequence, checkDigits, year, branch, court, unit}` (R11, DEC-312) |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 e C-NORM-8.
- Separadores (C-NORM-3): `-`, `.` e espaço ASCII, em qualquer posição e quantidade.
- Alfabeto: só dígitos ASCII `0`-`9`. Sem letras.
- Tamanho: exatamente 20 dígitos depois da normalização. Sem preenchimento. Zeros à esquerda contam.
- Forma canônica (C-NORM-6): 20 dígitos na ordem NNNNNNN DD AAAA J TR OOOO, por exemplo `72443206920251000000`.
- Máscara de exibição: `NNNNNNN-DD.AAAA.J.TR.OOOO` (quantidade de dígitos 7, 2, 4, 1, 2, 4).

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `legalProcess.R1` | Depois da normalização o valor tem exatamente 20 dígitos ASCII, na ordem NNNNNNN, DD, AAAA, J, TR, OOOO (7, 2, 4, 1, 2, 4 dígitos) | todas | `res-cnj-65-2008` art. 1º (formato como citado em `dr-a19`); C-NORM-1, C-NORM-4, C-NORM-7 | consensus | cited |
| `legalProcess.R2` | Os separadores são `-`, `.` e espaço ASCII, em qualquer posição. Qualquer outro caractere torna o valor inválido. `/` não é separador | todas | C-NORM-3 | convention | - |
| `legalProcess.R3` | DD para geração. Passos: (1) escreva NNNNNNN, AAAA, J, TR, OOOO como dígitos nessa ordem e acrescente `00`. Esse número de 20 dígitos é N. (2) r = N mod 97. (3) DD = 98 - r, escrito com dois dígitos. | generate | `dr-a19` (fórmula, citando art. 1º §2º); módulo lido em `res-cnj-65-2008` | consensus | cited |
| `legalProcess.R4` | Conferência. Passos: (1) normalize (R1, R2). (2) Escreva NNNNNNN, AAAA, J, TR, OOOO e DD nessa ordem (DD por último, 20 dígitos). (3) Calcule o inteiro mod 97. (4) O valor passa se o resto for 1 (ISO 7064 MOD 97-10). | isValid | `res-cnj-65-2008` art. 1º §2º (módulo, lido); `dr-a19` (ordem). O "== 117" de `dr-a19` está errado | consensus | cited |
| `legalProcess.R5` | R4 é o mesmo teste que N x 100 + DD ≡ 1 (mod 97). A geração (R3) dá DD só de 02 a 98. Mas para três restos o R4 também passa outro DD: r = 0 passa 01 (e 98), r = 1 passa 00 (e 97), r = 96 passa 99 (e 02). `isValid` aceita esses casos: aplica o teste literal (DEC-40). | isValid | derivado de R3 e R4 (conferido com python, ver exemplos); DEC-40 | consensus | cited |
| `legalProcess.R6` | `isValid` confere só os dígitos verificadores (R4). Não confere J, TR nem OOOO com a tabela de segmentos (R7). | isValid | `dr-a19` traz só o teste mod 97; ponto em aberto 1 | convention | - |
| `legalProcess.R7` | Tabela de segmentos (dado de referência, não usada por R4 nem por R8). J é o segmento do Judiciário, TR o código do tribunal, OOOO a unidade de origem. A tabela completa (J, TR e OOOO, e o mapa TR-UF) está em `spec/domains/legalProcess/rules.pt-br.md`, na 'Tabela de segmentos (R7)'. | nenhuma ainda | `dr-a19` (Tier 2, citando anexos da Resolução; J = 7 incompleto) | consensus | cited |
| `legalProcess.R8` | `format` devolve a máscara `NNNNNNN-DD.AAAA.J.TR.OOOO` para um valor que cumpre R1 e R2. Não roda R4 (C-SIG-2). | format | C-SIG-2; `dr-a19` (máscara) | consensus | cited |
| `legalProcess.R9` | `generate` devolve um valor de 20 dígitos que cumpre R1, R3 e R4. Vem na forma canônica salvo `formatted: true`, quando usa a máscara (R8). Os campos NNNNNNN, AAAA, J, TR e OOOO são dígitos decimais sorteados ao acaso, cada um com a mesma chance; o gerador não consulta a tabela de segmentos (ponto em aberto 3). DD vem de R3. Só para teste: um número gerado pode coincidir com um processo real. | generate | C-SIG-5 | convention | - |
| `legalProcess.R10` | `parse` devolve a forma canônica (C-NORM-6): os 20 dígitos de NNNNNNN, DD, AAAA, J, TR, OOOO, sem separadores, quando R1 e R2 valem. Não roda R4 (C-SIG-2). Caso contrário, `invalid_input` | parse | C-SIG-2, C-NORM-6; R1, R2 | convention | - |
| `legalProcess.R11` | `getInfo` devolve `{sequence, checkDigits, year, branch, court, unit}`, tudo como texto: as partes da forma canônica na ordem da R1 (7, 2, 4, 1, 2, 4 dígitos), com zeros à esquerda. Os nomes dos campos são nossos (DEC-312). Lê só o layout: não procura segmento nem tribunal (R13) | getInfo | `res-cnj-65-2008` art. 1 §2 (layout, lido); DEC-312 | convention | - |
| `legalProcess.R12` | `getInfo` levanta `invalid_input` quando R1 ou R2 falha. Quando R1 e R2 valem e R4 falha, levanta `invalid_check_digit` (C-SIG-6: funções inspect precisam de valor válido) | getInfo | C-SIG-6, C-ERR-1; R4 | convention | - |
| `legalProcess.R13` | `parse` e `getInfo` não decidem se J, TR ou OOOO existem (ponto em aberto 1). Um valor cujo segmento não está na tabela da R7 continua passando R10 e R11 quando R4 vale | parse, getInfo | ponto em aberto 1; R6 | convention | - |

Mapa de restos de R3 (mapa completo, 97 valores, sem padrão). Leia r na primeira coluna mais o deslocamento da coluna:

| r | +0 | +1 | +2 | +3 | +4 | +5 | +6 | +7 | +8 | +9 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 98 | 97 | 96 | 95 | 94 | 93 | 92 | 91 | 90 | 89 |
| 10 | 88 | 87 | 86 | 85 | 84 | 83 | 82 | 81 | 80 | 79 |
| 20 | 78 | 77 | 76 | 75 | 74 | 73 | 72 | 71 | 70 | 69 |
| 30 | 68 | 67 | 66 | 65 | 64 | 63 | 62 | 61 | 60 | 59 |
| 40 | 58 | 57 | 56 | 55 | 54 | 53 | 52 | 51 | 50 | 49 |
| 50 | 48 | 47 | 46 | 45 | 44 | 43 | 42 | 41 | 40 | 39 |
| 60 | 38 | 37 | 36 | 35 | 34 | 33 | 32 | 31 | 30 | 29 |
| 70 | 28 | 27 | 26 | 25 | 24 | 23 | 22 | 21 | 20 | 19 |
| 80 | 18 | 17 | 16 | 15 | 14 | 13 | 12 | 11 | 10 | 09 |
| 90 | 08 | 07 | 06 | 05 | 04 | 03 | 02 | - | - | - |

Exemplo calculado (R3 e R4, `7244320-69.2025.1.00.0000`):

1. Base N = `7244320` `2025` `1` `00` `0000` `00` = `72443202025100000000` (20 dígitos).
2. r = N mod 97 = 29.
3. DD = 98 - 29 = 69. É o DD deste número.
4. Conferência (R4): `7244320` `2025` `1` `00` `0000` `69` = `72443202025100000069`. O mod 97 dá 1: válido.

Tabela de segmentos (R7). A coluna TR é o código de cada J. É dado de referência até o ponto em aberto 1 ser decidido.

| J | Segmento | TR (código do tribunal) | OOOO (unidade de origem) |
|---|---|---|---|
| 1 | STF | 00 | 0000 (processos originários) |
| 2 | CNJ | 00 | 0000 |
| 3 | STJ | 00 | 0000 |
| 4 | Justiça Federal | 90 (CJF), 01-06 (TRF1 a TRF6) | subseções judiciárias; 0000 no TRF |
| 5 | Justiça do Trabalho | 00 (TST), 90 (CSJT), 01-24 (TRT1 a TRT24) | varas do trabalho; 0000 no TRT/TST |
| 6 | Justiça Eleitoral | 00 (TSE), 01-27 (TREs, um por UF) | zonas eleitorais; 0000 no TRE/TSE |
| 7 | Justiça Militar da União | 00 (STM) e códigos das circunscrições militares (Anexo V não extraído por completo) | auditorias militares; 0000 no STM. Códigos não confirmados |
| 8 | Justiça Estadual, do DF e Territórios | 01-27 (TJs, um por UF) | foros de tramitação; 0000 no TJ |
| 9 | Justiça Militar Estadual | código do TJM do estado (por exemplo 21 para RS, TJM-RS) | auditorias militares estaduais |

Mapa de TR para J = 6, 8 e 9, como listado em `dr-a19` (ordem não confirmada, ponto em aberto 4):

| TR | UF | TR | UF | TR | UF |
|---|---|---|---|---|---|
| 01 | AC | 10 | MA | 19 | RJ |
| 02 | AL | 11 | MT | 20 | RN |
| 03 | AP | 12 | MS | 21 | RS |
| 04 | AM | 13 | MG | 22 | RO |
| 05 | BA | 14 | PA | 23 | RR |
| 06 | CE | 15 | PB | 24 | SC |
| 07 | DF | 16 | PR | 25 | SE |
| 08 | ES | 17 | PE | 26 | SP |
| 09 | GO | 18 | PI | 27 | TO |

## Casos de borda

- `""` e `"   "`: `isValid` false; `format` lança `invalid_input` (R1). Convenção.
- `"7244320-69.2025.1.00.0000"`, `"72443206920251000000"` e ` 7244320-69.2025.1.00.0000 ` normalizam para o mesmo valor (R2). Convenção.
- `"7244320/69.2025.1.00.0000"`: `/` não é separador, então inválido (R2). Convenção.
- 19 dígitos (`"7244320-69.2025.1.00.000"`) ou 21 dígitos: inválido (R1). Sem preenchimento (C-NORM-7).
- Qualquer letra, ou dígito de largura total ou árabe-índico: inválido (R1, C-NORM-4).
- Zeros à esquerda contam: `0000100-...` não é `100-...` (C-NORM-1).
- DD `00` é inválido, salvo se a base tiver r = 1 (R4, R5). Exemplo `7244320-00.2025.1.00.0000`, onde r = 29.
- DD `01` numa base com r = 0: válido (R5, DEC-40). Exemplo `1000046-01.2025.8.26.0000`.
- DD `99` numa base com r = 96: válido (R5, DEC-40).
- O exemplo do anexo `0000100-15.2008.4.03.0000`: inválido. O DD que deveria ter é 52. É canário de "tem de falhar" (DEC-64), não vetor positivo.
- Segmentos como J = 0 ou um TR fora da tabela: `isValid` ignora (R6) se o DD estiver certo. Ponto em aberto 1.
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

Todos os valores foram conferidos rodando os passos de R3 e R4 (mod 97) em Python.

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `7244320-69.2025.1.00.0000` | isValid | true | R1, R2, R4 | derived | Do número do STF em `dr-a19` (ADI 7898), sequencial trocado aqui, dígitos verificadores mantidos. Canônico `72443206920251000000` |
| `7654321-75.2026.4.03.0001` | isValid | true | R1, R2, R4 | derived | Número inventado. DD calculado com R4. Canônico `76543217520264030001` |
| `8676168-34.2008.9.21.0000` | isValid | true | R1, R2, R4 | derived | Do vetor de ouro do br-validators, via `dr-a19` (referência 17), sequencial trocado aqui, dígitos verificadores mantidos. Canônico `86761683420089210000` |
| `0000100-52.2008.4.03.0000` | isValid | true | R3, R4 | derived | Número do anexo com o DD que `dr-a19` dá (52). Canônico `00001005220084030000` |
| `0000100-15.2008.4.03.0000` | isValid | false | R4 | official | Impresso nos anexos da Res. 65/2008 (`dr-a19` diz Anexos I a VII). Só canário de "tem de falhar" (DEC-64) |
| `7244320-00.2025.1.00.0000` | isValid | false | R4, R5 | derived | DD 00 falha: esta base tem r = 29, e 00 só passa com r = 1 |
| `1000046-98.2025.8.26.0000` | isValid | true | R3, R4 | derived | Base com r = 0: o DD gerado é 98 |
| `1000046-01.2025.8.26.0000` | isValid | true | R4, R5 | derived | Mesma base, DD 01 também passa no R4 (DEC-40) |
| `72443206920251000000` | format | `7244320-69.2025.1.00.0000` | R8 | derived | Máscara |
| `00001001520084030000` | format | `0000100-15.2008.4.03.0000` | R8 | derived | Format não roda R4: a saída é a máscara de um número inválido |
| `7244320-69.2025.1.00.000` (19 dígitos) | format | erro `invalid_input` | R1 | convention | C-NORM-7 |
| `7244320/69.2025.1.00.0000` | format | erro `invalid_input` | R2 | convention | C-NORM-3 |
| sem opções | generate | 20 dígitos, canônico, `isValid` true | R3, R4, R9 | model | Propriedade (oráculo) |
| `{formatted: true}` | generate | casa com `^\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}$`, `isValid` true | R8, R9 | model | Propriedade (oráculo) |
| `1000046-01.2025.8.26.0000` | parse | `10000460120258260000` | R10 | derived | forma canônica |
| `1000046-01.2025.8.26.0000` | getInfo | `{sequence: "1000046", checkDigits: "01", year: "2025", branch: "8", court: "26", unit: "0000"}` | R11 | derived | R4 passa com DD 01 (ponto em aberto 2) |
| `00000000000000000000` | getInfo | erro `invalid_check_digit` | R12 | derived | N mod 97 é 0, não 1 |
| `7244320-69.2025.1.00.000` (19 dígitos) | parse | erro `invalid_input` | R10 | convention | C-NORM-7 |

Ida e volta (C-SIG-3, quando `parse` tiver doc): para todo `x` em que `parse(x)` dá certo, `parse(format(parse(x))) == parse(x)` e `isValid(x) == isValid(format(parse(x)))`.

## Pontos em aberto

1. **Conferência de segmentos no `isValid`.** `dr-a19` traz uma tabela de segmentos com o título "Códigos TR Válidos", mas o único teste de validação citado em alguma fonte é o mod 97. Hoje o `isValid` confere só os dígitos verificadores (R6). Em aberto: `isValid` deve também conferir J (1 a 9), TR por J e OOOO por J? Se sim, os exemplos e a tabela de TR viram normativos, e J = 0 vira inválido. `getInfo` devolve só as partes (R11), então não depende dessa resposta.
2. **Dois DD passam para r = 0, 1 e 96 (R5).** A geração nunca dá 00, 01 ou 99. Decidido pela DEC-40: `isValid` aplica o teste literal e aceita. Exemplo: `1000046-01.2025.8.26.0000` é `true`.
3. **Como o `generate` escolhe NNNNNNN, AAAA, J, TR e OOOO.** Em aberto: como o `generate` deve escolher esses campos? Dígitos aleatórios podem gerar segmentos que não existem. Valores fixos ou válidos pela tabela dão números plausíveis. Até lá só R4 é garantido.
4. **Ordem de TR para J = 6, 8 e 9.** `dr-a19` chama a ordem de "ordem alfabética UF", mas a lista dele (AC, AL, AP, AM, ...) não é ordenada pelo código da UF. Bate com a ordem pelo nome completo, exceto que SE e SP estão trocados (SE é 25, SP é 26). Em aberto: qual é a ordem do anexo da Res. 65/2008? Para qualquer busca de TR use essa ordem, não esta lista.
5. **J = 7 (Justiça Militar da União).** O Anexo V não foi extraído por completo de `dr-a19`. Os códigos das circunscrições militares são desconhecidos.
6. **Alterações.** `dr-a19` diz que a Res. CNJ 223/2016 altera a 65/2008, e `cnj-res-477-2022` também altera. Nenhum dos dois textos sobre o §2 foi lido. Em aberto: o §2 segue sem mudança, e a 477/2022 é a única alteração em vigor?
7. **Exemplos.** As linhas 131 e 133 vêm de `dr-a19` (ADI 7898 e o vetor do br-validators). O sequencial foi trocado aqui, então os dígitos verificadores e os resultados valem, mas os números não são os publicados. Os números publicados precisam ser conferidos na fonte antes de servirem de evidência.
8. **Localização nos anexos.** `dr-a19` põe os números de exemplo nos Anexos I a VII e o algoritmo no Anexo VIII. Confirmar as duas coisas quando o texto da Resolução for lido.
