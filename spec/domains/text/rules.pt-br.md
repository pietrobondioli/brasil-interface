# Auxiliares de texto (`text`)

> Catálogo (gerado, não editar): família `words-and-text` · `text.capitalize` (pendente), `text.removeAccents` (pendente)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

Duas funções para texto que uma pessoa lê ou digita. `capitalize` põe a primeira letra em maiúscula. `removeAccents` tira os acentos das letras do português. Nenhuma delas confere o texto nem recusa um valor. Nenhuma lei, ato ou norma diz o que elas devem devolver. Por isso, cada regra aqui é uma convenção desta especificação: a tabela de acentos e de caixa do C-NORM-10 (DEC-77), e o sentido de `capitalize` (DEC-136).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `unicode-uax15` | Unicode Standard Annex #15, Unicode Normalization Forms, revisão 58 (Unicode 18.0.0, 2026-08-12) | 2 | §1.2 | read | Arquivada em `spec/evidence/unicode-uax15.txt`. Não é fonte de regra aqui: o C-NORM-10 diz que não há normalização Unicode, então uma letra decomposta não se dobra. Fica como referência do que é NFD. |

Nenhuma fonte define o sentido de `capitalize`, nem a lista de letras acentuadas. Os dois vêm desta especificação (C-NORM-10, DEC-77, DEC-136).

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `text.capitalize` | convert · **pendente** | `(value: string) -> string` | nenhuma | nenhum (valor vazio devolve string vazia) |
| `text.removeAccents` | convert · **pendente** | `(value: string) -> string` | nenhuma | nenhum (valor vazio devolve string vazia) |

## Normalização

Nenhuma regra C-NORM se aplica à entrada: estas funções não fazem trim, não limitam o tamanho (o C-NORM-8 é para identificadores) e não conferem o alfabeto. A tabela de acentos e caixa é o C-NORM-10. Todo ponto de código fora da tabela volta como entrou.

## Regras

| Id da regra | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `text.R1` | `capitalize` põe o primeiro ponto de código em maiúscula, pelos pares de caixa do C-NORM-10 (`a`-`z` ASCII e os pares de letras da tabela). Todo outro ponto de código volta sem mudança, inclusive o resto do valor | capitalize | C-NORM-10 (DEC-77) para os pares; DEC-136 para a escolha de mudar só a primeira letra | convention | - |
| `text.R2` | `capitalize` usa o mapeamento simples e sem locale do C-NORM-10. Não há regra turca: `i` vira `I` e o `ı` sem ponto não está nos pares | capitalize | C-NORM-10 (DEC-77) | convention | - |
| `text.R3` | `removeAccents` dobra as letras da tabela do C-NORM-10 para a letra base: `á à â ã ä` para `a`, `ç` para `c`, `é ê` para `e`, `í` para `i`, `ó ô õ` para `o`, `ú ü` para `u`, e o mesmo em maiúscula. Nada mais dobra | removeAccents | C-NORM-10 (DEC-77) | convention | - |
| `text.R4` | Não há normalização Unicode. Uma letra base seguida de marca combinante (por exemplo `a` e U+0301) não dobra, e a marca fica. Letra fora da tabela fica, por exemplo `ß`, `ø`, `đ`, `æ`, `ñ`, `è` | removeAccents, capitalize | C-NORM-10 (DEC-77) | convention | - |
| `text.R5` | Nenhuma das duas funções levanta erro para uma string. Valor vazio devolve string vazia | capitalize, removeAccents | C-SIG-1 (nenhuma conferência do valor) | convention | - |

Exemplo trabalhado: `removeAccents("ação")` devolve `"acao"` (R3). `capitalize("josé da silva")` devolve `"José da silva"` (R1): só a primeira letra muda, então `capitalize` não faz um título.

## Casos de borda

- `""`: as duas devolvem `""` (R5).
- `"ßa"`: `capitalize` devolve `"ßa"`, porque `ß` não está nos pares (R1).
- `"ação"` com um acento agudo combinante depois do `a` (decomposto): `removeAccents` devolve o texto decomposto sem mudança (R4).
- `"ñ"` e `"è"`: não estão na tabela, então ficam (R4). Nenhuma das duas letras é usada no português do Brasil.
- `"ı"` (i sem ponto): não está nos pares, então fica (R2).
- `"  ação"` (espaços no início): `capitalize` não muda o começo, porque espaço não tem caixa (R1). Não há trim.
- Valor de qualquer tamanho: as duas funções tratam. Nenhuma regra de tamanho se aplica (R5).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `"ação"` | removeAccents | `"acao"` | R3 | convention | tabela do C-NORM-10 |
| `"São Paulo"` | removeAccents | `"Sao Paulo"` | R3 | convention | tabela do C-NORM-10 |
| `"Ç"` | removeAccents | `"C"` | R3 | convention | tabela do C-NORM-10 |
| `"ø"` | removeAccents | `"ø"` | R4 | convention | C-NORM-10 (fora da tabela) |
| `"ação"` | capitalize | `"Ação"` | R1 | convention | R1 |
| `"josé da silva"` | capitalize | `"José da silva"` | R1 | convention | R1 |
| `"ßa"` | capitalize | `"ßa"` | R1 | convention | R1 |
| `""` | capitalize | `""` | R5 | convention | R5 |

Propriedades (C-SIG-3): `removeAccents(removeAccents(x)) == removeAccents(x)`. `capitalize(capitalize(x)) == capitalize(x)`.

## Pontos em aberto

1. **Sentido de `capitalize` (DEC-136).** O sentido escolhido é "primeira letra em maiúscula, o resto sem mudança". O outro sentido comum, "primeira letra em maiúscula, o resto em minúscula", mudaria nomes como `"McDonald"`. Em aberto: confirmar a escolha.
2. **Letras fora da tabela (C-NORM-10).** `è`, `ì`, `ò`, `ù` e `ñ` não dobram. Não são letras do português. Em aberto: se a tabela deve crescer. Uma mudança seria um DEC novo.
3. **Sem fonte para as duas: pendente.** As duas continuam pendentes. `spec/tools/catalog.py` (`written_errors`) aceita função escrita só com regra `official` ou `consensus`, e estas funções têm só regras de convenção. `conventions.md` (proveniência `none`) diz que funções auxiliares de texto ficam com `none`. Em aberto: deixar o verificador aceitar `none` para essas funções, ou rotulá-las `consensus` (DEC-60). Decidir antes de serem escritas.
