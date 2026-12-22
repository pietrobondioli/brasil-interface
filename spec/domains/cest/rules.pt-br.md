# CEST (`cest`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `cest.format` (official, read, ainda sem contrato), `cest.get` (official, read, ainda sem contrato), `cest.isValid` (official, read, ainda sem contrato), `cest.parse` (official, read, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CEST (Código Especificador da Substituição Tributária) tem 7 dígitos, escritos como `SS.III.SS`. Identifica um bem ou mercadoria no regime de substituição tributária do ICMS, pelo Convênio ICMS 142/2018. Os dois primeiros dígitos são o segmento (Anexo I), os três seguintes são o item dentro do segmento e os dois últimos são a especificação do item. Cada item liga-se a uma ou mais posições da NCM/SH.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `conv-icms-142-2018` | Convênio ICMS 142/2018 (CEST): cláusula sexta, inciso IV, e Anexos I a XXVI | 1 | Cláusula sexta, IV, alíneas a a c; Anexo I (segmentos); Anexos II a XXVI (itens com CEST, NCM e descrição) | read | Lido no texto arquivado, que traz o histórico de alterações. O Anexo I lista os segmentos 01 a 26 e 28. Os segmentos 15 e 18 constam do Anexo I, mas o texto arquivado não traz item com esses segmentos. O texto tem cerca de 1.054 códigos distintos, com alterações |

O que a fonte **não** resolve de forma final: quais itens estão em vigor depois de cada alteração. Isso exige ler as notas de cada item, e a tabela de dados desse trabalho ainda não foi construída. Por isso a regra R5 não pode ser implementada agora.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cest.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `cest.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cest.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cest.get` | lookup | `(value: string) -> Cest \| none` | nenhuma | nenhum (retorna `none`) |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-7. C-NORM-5 não se aplica (só dígitos).
- Separadores (C-NORM-3): o ponto `.` e o espaço ASCII, em qualquer posição.
- Alfabeto: 7 dígitos ASCII. Posições 1 e 2, segmento; posições 3 a 5, item; posições 6 e 7, especificação.
- Forma canônica: `0100100`. Máscara de exibição: `01.001.00` (`SS.III.SS`).

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cest.R1` | Depois da normalização, o valor tem 7 dígitos ASCII | all | `conv-icms-142-2018` (cláusula sexta, IV: "composto por 7 (sete) dígitos"); C-NORM-7 | official | read |
| `cest.R2` | Posições 1 e 2: segmento do bem. Posições 3 a 5: item do segmento. Posições 6 e 7: especificação do item | all | `conv-icms-142-2018` (cláusula sexta, IV, alíneas a a c) | official | read |
| `cest.R3` | Os separadores são o ponto e o espaço ASCII, em qualquer posição. Qualquer outro caractere torna o valor inválido | all | C-NORM-3 | convention | n/a |
| `cest.R4` | O segmento (posições 1 e 2) deve estar na lista do Anexo I: 01 a 26 e 28. O 27 não consta do Anexo I | isValid, get | `conv-icms-142-2018` (Anexo I, segmentos) | official | read |
| `cest.R5` | `isValid` é verdadeiro quando o código passa em R1, R2 e R4 e é um item em vigor listado nos Anexos II a XXVI. A lista de itens em vigor é uma tabela de dados, ainda não construída (ponto em aberto 1) | isValid | `conv-icms-142-2018` (Anexos II a XXVI e suas notas de alteração) | official | read |
| `cest.R6` | `get` devolve o item do código: o código canônico, o segmento (nome do Anexo I), a descrição, o número do item no anexo e a lista de NCM do item. Devolve `none` quando R5 não vale (C-NULL-1) | get | `conv-icms-142-2018` (colunas de cada anexo: ITEM, DESCRIÇÃO, NCM) | official | read |
| `cest.R7` | `format` devolve `SS.III.SS` a partir de um valor que satisfaz R1 e R3. Não confere R4 e R5 (C-SIG-2) | format | `conv-icms-142-2018` (forma `01.001.00` nos anexos); C-SIG-2 | official | read |
| `cest.R8` | `parse` devolve a forma canônica (7 dígitos) de um valor que satisfaz R1 e R3. Não confere R4 e R5 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |

## Casos de borda

- `""` e `"   "`: `isValid` false; `format` e `parse` dão `invalid_input` (R1); `get` dá `none`. Convenção.
- `"01.001.00"`, `"0100100"` e `" 01 001 00 "`: válidos (R3). Os três dão a forma canônica `0100100`.
- `"01.001.0"` (6 dígitos): inválido (R1). Sem preenchimento.
- `"99.999.99"`: inválido (R4). O segmento 99 não consta do Anexo I.
- `"27.000.00"`: inválido (R4). O segmento 27 não consta do Anexo I.
- `"15.001.00"` e `"18.001.00"`: segmentos 15 e 18 constam do Anexo I, mas o texto arquivado não tem item com eles. A resposta depende da tabela de dados (ponto em aberto 2).
- `"01.001.0A"`: inválido (R1). Letra no lugar de dígito.
- `"０１.００１.００"` (dígitos de largura cheia): inválido (C-NORM-4).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `01.001.00` | isValid | true | R1, R2, R4, R5 | official | `conv-icms-142-2018` (Anexo II, item 1.0, segmento 01 Autopeças) |
| `01.001.00` | get | segmento `Autopeças`; descrição "Catalisadores em colmeia cerâmica ou metálica para conversão catalítica de gases de escape de veículos e outros catalisadores"; NCM `3815.12.10` e `3815.12.90` | R6 | official | `conv-icms-142-2018` (Anexo II, item 1.0) |
| `0100100` | format | `01.001.00` | R7 | derived | forma canônica de `01.001.00` |
| `0100100` | isValid | true | R3, R5 | derived | canônico de `01.001.00` |
| `99.999.99` | isValid | false | R4 | derived | segmento 99 não consta |
| `01.001.0` | parse | `invalid_input` | R1 | derived | 6 dígitos |
| `01.001.0A` | isValid | false | R1 | derived | letra |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **Tabela de dados dos itens** (R5 e R6). O texto arquivado tem cerca de 1.054 códigos distintos, em 1.598 linhas, com itens revogados e alterados. A lista em vigor precisa ser extraída e conferida item a item. Enquanto isso, `isValid` e `get` não podem ser implementados com segurança. Próximo passo: montar a tabela de dados com as notas de alteração.
2. **Segmentos 15 e 18.** Constam do Anexo I, mas o texto arquivado não tem item com eles. A recomendação é que `isValid` seja falso para eles até a tabela de dados mostrar um item em vigor.
3. **NCM na saída de `get`.** A NCM aparece com pontos (`3815.12.10`). A forma canônica da NCM segue o domínio de NCM (`siscomex-ncm`), que ainda não tem documento. Por enquanto a lista sai como aparece no anexo.
