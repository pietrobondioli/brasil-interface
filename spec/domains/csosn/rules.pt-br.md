# CSOSN do Simples Nacional (`csosn`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `csosn.isValid` (official, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CSOSN (Código de Situação da Operação no Simples Nacional) tem 3 dígitos. Ele substitui a Tabela B do CST para o optante do Simples Nacional, e só vale quando o CRT (Código de Regime Tributário) é 1 ou 4. O conjunto tem 10 códigos. O CRT e o CSOSN estão no Convênio s/nº de 15/12/1970, Anexo III e Anexo III-A.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `confaz-cvsn-1970` | Convênio s/nº de 15/12/1970 (consolidado), Anexo III (CRT) e Anexo III-A (CSOSN), com as notas explicativas | 1 | Art. 5º-B (CSOSN); Anexo III-A (tabela de 10 códigos, Ajuste SINIEF 39/23, efeitos a partir de 01.10.24); nota explicativa do Anexo III-A (uso só com CRT 1 ou 4) | read | Lido no texto arquivado. O Anexo III-A não tem versão anterior no arquivo, então não há histórico de códigos a conferir |

Divergência a registrar: o art. 5º-B tem efeito a partir de 01.12.23, mas o Anexo III-A tem efeito a partir de 01.10.24. Este documento usa o conjunto de 10 códigos em vigor a partir de 01.10.24. O que valia entre 01.12.23 e 30.09.24 não foi conferido.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `csosn.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-7.
- Separadores (C-NORM-3): o espaço ASCII, em qualquer posição: as pontas por C-NORM-2, o meio por C-NORM-3 (DEC-155). Nenhum outro separador.
- Alfabeto: 3 dígitos ASCII.
- Forma canônica: `ABC`, por exemplo `101`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `csosn.R1` | Depois da normalização, o valor tem 3 dígitos ASCII | isValid | `confaz-cvsn-1970` (Anexo III-A, código de 3 dígitos); C-NORM-7 | official | read |
| `csosn.R2` | Os espaços saem em qualquer posição: os das pontas por C-NORM-2, os do meio do valor por C-NORM-3 (DEC-155). Qualquer outro caractere torna o valor inválido | isValid | C-NORM-3, C-NORM-4 | convention | n/a |
| `csosn.R3` | O valor é um dos 10 códigos do Anexo III-A: 101, 102, 103, 201, 202, 203, 300, 400, 500, 900 | isValid | `confaz-cvsn-1970` (Anexo III-A, tabela de códigos) | official | read |
| `csosn.R4` | O CSOSN só vale no documento quando o CRT é 1 ou 4. `isValid` não recebe o CRT e não faz essa checagem | none (use rule) | `confaz-cvsn-1970` (Anexo III-A, nota explicativa: "exclusivamente quando o CRT for igual a '1' ou '4'") | official | read |
| `csosn.R5` | `isValid` é verdadeiro quando R1 a R3 valem. R4 é regra de uso, fora de `isValid` | isValid | conjunção de R1 a R3 | convention | n/a |

Tabela de códigos em vigor (descrições resumidas, o texto completo está no Anexo III-A):

| Código | Descrição resumida |
|---|---|
| 101 | Tributada pelo Simples Nacional com permissão de crédito |
| 102 | Tributada pelo Simples Nacional sem permissão de crédito |
| 103 | Isenção do ICMS no Simples Nacional para faixa de receita bruta |
| 201 | Tributada com permissão de crédito e com cobrança do ICMS por substituição tributária |
| 202 | Tributada sem permissão de crédito e com cobrança do ICMS por substituição tributária |
| 203 | Isenção para faixa de receita bruta e com cobrança do ICMS por substituição tributária |
| 300 | Imune |
| 400 | Não tributada pelo Simples Nacional |
| 500 | ICMS cobrado anteriormente por substituição tributária (substituído) ou por antecipação |
| 900 | Outros |

## Casos de borda

- `""` e `"   "`: `isValid` false (R1). Convenção.
- `"101"`: válido. Código com permissão de crédito.
- `"900"`: válido. Código "Outros".
- `"500"`: válido como CSOSN. O mesmo valor é um CST válido (A = 5, BB = 00, `cst`), com outro sentido. Os dois conjuntos não se misturam: o uso depende do CRT.
- `"102"`: válido como CSOSN. Também é um CST válido (A = 1, BB = 02). Mesmo texto, dois códigos diferentes, conforme o CRT.
- `"104"`: inválido (R3). Não está na tabela.
- `"000"`: inválido (R3).
- `"012"`: inválido (R3). É um valor de CST revogado, não de CSOSN.
- `"1001"` (4 dígitos): inválido (R1).
- `"10"` (2 dígitos): inválido (R1).
- `"A01"` (uma letra) e `"1.01"` (outro separador): inválidos (R2). `"1 01"` (espaço no meio): válido, como `101` (R2, C-NORM-3).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `101` | isValid | true | R1, R3 | derived | Anexo III-A, código 101 |
| `900` | isValid | true | R1, R3 | derived | Anexo III-A, código 900 |
| `500` | isValid | true | R1, R3 | derived | Anexo III-A, código 500 |
| `104` | isValid | false | R3 | derived | 104 não está no Anexo III-A |
| `000` | isValid | false | R3 | derived | 000 não está no Anexo III-A |
| `1001` | isValid | false | R1 | derived | 4 dígitos |
| ` 101 ` | isValid | true | R1, R3 | derived | espaço nas pontas (C-NORM-2) |

Propriedades (C-SIG-3): `isValid` não tem `format` nem `parse` nesta versão, então não há propriedade de ida e volta a conferir.

## Pontos em aberto

1. **Efeito entre 01.12.23 e 30.09.24.** O art. 5º-B já cita o CSOSN a partir de 01.12.23, mas o Anexo III-A só vale a partir de 01.10.24. Não sabemos qual tabela valia nesse intervalo. Próximo passo: ler a redação anterior do art. 5º-B e do Anexo III-A no texto arquivado, se existir, ou no Ajuste SINIEF 39/23.
2. **Uso com CRT** (R4). `isValid` aceita 101 mesmo com CRT 3. Se o produto precisar barrar essa combinação, a função precisa receber o CRT como entrada. Isso é decisão de produto (DEC-113).
