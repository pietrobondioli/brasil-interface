# PIS/PASEP (`pis`)

> Proveniência: **official** · Status da fonte: **report** · Família: `check-digit-documents` · Catálogo: `pis.isValid`, `pis.format`, `pis.parse`, `pis.generate` · Status: ship (D11)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O número PIS/PASEP é um número de 11 dígitos do trabalhador. Aparece como `XXX.XXXXX.XX-X`, por exemplo `100.27230.88-8`. O último dígito é o dígito verificador. O relatório de pesquisa profunda (A6) trata NIT, PIS e PASEP como um só padrão de 11 dígitos. Também diz que os campos obrigatórios de NIS no eSocial Simplificado foram retirados após a Lei 14.534/2023, em favor do CPF.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `siprev-rv03` | SIPREV, Regras de Validação v1.14, RV_03 (Dataprev/INSS) | 1 | RV_03; página não capturada | report | Traz o algoritmo de módulo 11 (segundo `dr-a6`). Não lido por nós. O rótulo Tier 1 vem do relatório, que cita a ref. 24 (um índice no GitHub de fontes oficiais) |
| `ans-sib-xml-2019` | ANS, Algoritmos, Aplicativo de carga SIB-XML (17/01/2019) | 1 | Seção 7, PIS/PASEP; página não capturada | report | Conflito: `sources.json` e `rules.md` §5 dizem lido. O resumo §4b diz que a seção 7 não foi analisada, e o relatório diz que o texto do PDF não pôde ser extraído. Fica como `report` até resolver (Pontos em aberto) |
| `dr-a6` | Pesquisa profunda, seção A6 (PIS / PASEP / NIT / NIS) | 2 | `deep-research.txt` linhas 174-190 | read | Pesos, regra do resto, a frase sobre dígitos iguais (errada, ver Pontos em aberto), cinco exemplos (citados à ref. 17, `unknown_url`), valor fictício do DF `13333333332` (citado à ref. 18, um artigo do eSocial, não o manual do DF) |

O que as fontes **não** resolvem: o texto do RV_03 e da seção 7 da ANS (não temos nenhum dos dois), e qualquer regra Tier 1 para o número zerado. Nenhuma fonte Tier 1 o rejeita; o código da ANS aceita (`rules.md` §5).

Citações erradas, não readicionar: GRRF da Caixa layout 028 (layout do FGTS; só o nome do serviço) e página 030 do INSS (só o nome do serviço). Ambas estão no resumo §4c. Usar o SIPREV RV_03.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `pis.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `pis.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `pis.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `pis.generate` | generate | `(options?) -> string` | `formatted: bool = false` (o catálogo não lista opções, ver Pontos em aberto) | nenhum |

## Normalização

- Valem C-NORM-1 a C-NORM-4, C-NORM-7 e C-NORM-8.
- Separadores (C-NORM-3): `.`, `-`, espaço ASCII. Não removemos "todo não dígito" (ver Pontos em aberto sobre o código da ANS).
- Alfabeto: só dígitos ASCII `0`-`9`. Sem letras.
- Tamanho: exatamente 11 depois da normalização. Sem preenchimento: `"1002723088"` não é completado.
- Forma canônica: 11 dígitos, `10027230888`.
- Máscara de exibição: `XXX.XXXXX.XX-X` (grupos de 3, 5, 2 e 1 dígitos).

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `pis.R1` | Depois da normalização o valor tem exatamente 11 dígitos ASCII. Qualquer outro tamanho ou caractere torna o valor inválido | todas | `siprev-rv03` e `dr-a6` (11 dígitos); `ans-sib-xml-2019` §7 (tamanho 11); C-NORM-1 a C-NORM-7 | official | report |
| `pis.R2` | Os separadores são `.`, `-` e espaço, em qualquer posição e quantidade. Qualquer outro caractere torna o valor inválido | todas | C-NORM-3 (DEC-11) | convention | n/a |
| `pis.R3` | s = Σ dᵢ × wᵢ sobre os dígitos 1 a 10, com pesos w = 3, 2, 9, 8, 7, 6, 5, 4, 3, 2. O dígito 11 não entra na soma | isValid, generate | `siprev-rv03` (A6); `ans-sib-xml-2019` §7 | official | report |
| `pis.R4` | r = s mod 11. DV = 0 se r for 0 ou 1. Senão DV = 11 − r. O mapa completo está na tabela abaixo | isValid, generate | `siprev-rv03` (A6); `ans-sib-xml-2019` §7 | official | report |
| `pis.R5` | O dígito 11 deve ser igual ao DV de R4. Senão o valor é inválido | isValid | `siprev-rv03` (A6) | official | report |
| `pis.R6` | `00000000000` é inválido. Ele passa em R3 a R5 (s = 0, DV = 0), e só esta regra o rejeita | isValid, generate | D11; C-PROV-1 (convenção) | convention | n/a |
| `pis.R7` | format devolve `XXX.XXXXX.XX-X` para um valor que cumpre R1 e R2. Não confere R3 a R6 (C-SIG-2) | format | C-SIG-2, C-NORM-6; máscara de `dr-a6` | official | report |
| `pis.R8` | parse devolve a forma canônica (11 dígitos) para um valor que cumpre R1 e R2. Não confere R3 a R6 | parse | C-SIG-2, C-NORM-6 | convention | n/a |
| `pis.R9` | generate devolve um valor que cumpre R1 e R3 a R6, portanto nunca `00000000000`. Os 10 dígitos de base são uniformes e aleatórios. Forma canônica, salvo `formatted: true`. Só para teste (C-SIG-5) | generate | C-SIG-5, C-NORM-6 | convention | n/a |

Mapa de restos de R4, completo:

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Exemplo calculado (`100.27230.88-8`):

- Dígitos 1 a 10: 1, 0, 0, 2, 7, 2, 3, 0, 8, 8. Produtos: 3, 0, 0, 16, 49, 12, 15, 0, 24, 16.
- s = 135. r = 135 mod 11 = 3. DV = 11 − 3 = 8.
- O dígito 11 é 8: válido.

Exemplo no ramo r < 2 (`00000000140`, calculado):

- s = 3·1 + 2·4 = 11. r = 0. DV = 0 (não 11). O dígito 11 é 0: válido.
- `00000000060`: s = 12, r = 1, DV = 0 (não 10). Válido.

## Casos de borda

- `""` e `"   "`: `isValid` false. `format` e `parse` lançam `invalid_input` (R1). Convenção.
- `"100.27230.88-8"`, `"10027230888"`, `" 100.27230.88-8 "`, `"100 27230 88 8"`: todos normalizam para `10027230888` e são válidos (R2). Convenção.
- `"100/27230/88-8"`: `/` não é separador de PIS, então o valor é inválido (R2). Convenção.
- Qualquer letra, por exemplo `"1002723088A"`: inválido (R1). Maiúscula ou minúscula, tanto faz.
- Dígitos de largura total (`１００２７２３０８８８`) ou dígitos árabe-índicos: inválido (C-NORM-4).
- `"1002723088"` (10 dígitos) ou `"100272308880"` (12 dígitos): inválido (R1). Sem preenchimento, sem corte.
- `"00000000000"`: `isValid` false por R6. `format` ainda devolve `000.00000.00-0` (R7, só forma).
- Strings de dígitos iguais `11111111111` a `99999999999`: só `00000000000` passa em R3 a R5. Para d = 1 a 9, a string `ddddddddddd` tem DV = 6, 1, 7, 2, 8, 3, 9, 4, 0 (s = 49d), mas o dígito 11 é d, então falha em R5.
- Zeros à esquerda contam: `"00000000140"` é válido (C-NORM-1).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).
- `"13333333332"` (o valor fictício do DF, de `dr-a6`) passa em R3 a R5, e `isValid` devolve true. Os mesmos dígitos são `133.33333.33-2`. Nenhuma fonte manda rejeitar (Pontos em aberto).
- `format` e `parse` não conferem dígitos verificadores (C-SIG-2): `format("12345678901")` devolve `123.45678.90-1` mesmo com o DV errado.
- O órgão emissor (INSS ou Caixa) não é inferido pelos primeiros dígitos. `dr-a6` diz que essa inferência é só heurística. Nenhuma função faz isso.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `100.27230.88-8` | isValid | true | R1-R5 | secondary | exemplo de `dr-a6` (s = 135, r = 3) |
| `012.34567.89-7` | isValid | true | R1-R5 | secondary | exemplo de `dr-a6` (s = 202, r = 4) |
| `120.12345.67-2` | isValid | true | R1-R5 | secondary | exemplo de `dr-a6` (s = 119, r = 9) |
| `133.33333.33-2` | isValid | true | R1-R5 | secondary | exemplo de `dr-a6` (s = 141, r = 9) |
| `170.33259.50-4` | isValid | true | R1-R5 | secondary | exemplo de `dr-a6` (s = 150, r = 7) |
| `13333333332` | isValid | true | R1-R5 | derived | valor fictício do DF em `dr-a6`; mesmos dígitos de `133.33333.33-2` |
| `00000000140` | isValid | true | R4 (r = 0) | derived | s = 11, r = 0, DV 0 |
| `00000000060` | isValid | true | R4 (r = 1) | derived | s = 12, r = 1, DV 0 |
| `12345678900` | isValid | true | R1-R5 | derived | s = 231, r = 0, DV 0 (vetor no estilo ANS, `rules.md` §5) |
| `10000000008` | isValid | true | R1-R5 | derived | s = 3, r = 3, DV 8 (vetor de `rules.md` §5) |
| `11111111116` | isValid | true | R1-R5 | derived | s = 49, r = 5, DV 6 (vetor de `rules.md` §5) |
| `98765432103` | isValid | true | R1-R5 | derived | s = 239, r = 8, DV 3 (vetor de `rules.md` §5) |
| `00000000000` | isValid | false | R6 (passa em R3-R5) | convention | D11 |
| `11111111111` | isValid | false | R5 | derived | DV deve ser 6 |
| `10027230889` | isValid | false | R5 | derived | DV deve ser 8 |
| `1002723088` | isValid | false | R1 | convention | C-NORM-7 |
| `100/27230/88-8` | isValid | false | R2 | convention | C-NORM-3 |
| `10027230888` | format | `100.27230.88-8` | R7 | derived | máscara |
| `12345678901` | format | `123.45678.90-1` | R7 | convention | C-SIG-2 (DV errado, format funciona mesmo assim) |
| `1002723088` | format | erro `invalid_input` | R1 | convention | C-NORM-7 |
| `100.27230.88-8` | parse | `10027230888` | R8 | convention | C-NORM-6 |
| nenhuma | generate | 11 dígitos, `isValid` true, não `00000000000` | R9 | model | propriedade (oráculo) |
| `{formatted: true}` | generate | casa com `^\d{3}\.\d{5}\.\d{2}-\d$` e `isValid` true | R9 | model | propriedade |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` tem sucesso, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`. Em todo sorteio, `isValid(generate()) == true`.

## Pontos em aberto

1. **Todos zeros ou todos iguais (D11 contra o relatório).** D11 manda rejeitar o zerado. A6 diz "00000000000 (e dígitos todos iguais)". A aritmética mostra que a frase do A6 está errada como explicação: uma string com um dígito d repetido 11 vezes tem s = 49d, então só d = 0 dá s = 0. As outras strings de dígitos iguais já falham em R5. "Rejeitar o zerado" e "rejeitar os iguais" dão o mesmo resultado. R6 está escrito como zerado, que é a regra exata. Pietro: confirmar a redação. A explicação do A6 não deve ser repetida nos docs.
2. **D11 é recomendação, não decisão.** Pietro precisa confirmar que `00000000000` é rejeitado como convenção de produto. O código da ANS aceita (`rules.md` §5).
3. **Qual citação foi lida.** D11 escolhe o SIPREV RV_03. Não o lemos, e o rótulo Tier 1 dele depende da ref. 24 do relatório. Para a seção 7 da ANS, `sources.json` e `rules.md` §5 dizem lido, e o resumo §4b diz não analisada. Isso deve ser resolvido antes de o selo `official` ficar definitivo (resumo §7, item 9).
4. **Remoção de não dígitos na ANS.** `rules.md` §5 cita o código da ANS como "non-digits stripped". Isso conflita com C-NORM-3 e DEC-11, que este doc segue.
5. **Notas do catálogo conflitam com C-SIG-2.** As notas do catálogo de `pis.format`, `pis.parse` e `pis.generate` dizem "all-zero rejected". C-SIG-2 diz que `format` e `parse` só conferem forma. Este doc não rejeita `00000000000` em `format` nem em `parse`. As notas do catálogo precisam de correção. Não foram alteradas aqui.
6. **Valor fictício do DF `13333333332`.** Passa em R3 a R5, então `isValid` devolve true. O A6 diz que o manual do DF o documenta como padrão fictício para trabalhadores sem NIS. O relatório cita a ref. 18 para isso, que é um artigo do eSocial, não o manual do DF. Pietro: aceitar como válido (comportamento atual), ou rejeitar como marcador conhecido. Nenhuma fonte manda rejeitar.
7. **Opção de `generate`.** O catálogo não lista opções para `pis.generate`. Este doc acrescenta `formatted: bool = false` por C-NORM-6. Confirmar.
8. **Vetores sem fonte.** Os exemplos do A6 são citados à ref. 17 (`unknown_url`), e dois têm o rótulo "vetor de ouro" sem fonte. Ficam só como `secondary`.
