# Número Global de Item Comercial (`gtin`)

> Catálogo (gerado, não editar): família `products` · `gtin.getInfo` (consensus, read, ainda sem contrato), `gtin.isValid` (consensus, read, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O GTIN identifica um produto comercial no mundo todo. Ele aparece no código de barras EAN e UPC. Tem 8, 12, 13 ou 14 dígitos, e o último é o dígito verificador. A GS1 define o formato. A GS1 é uma entidade de padronização, não um órgão do governo. Por isso as regras deste documento têm proveniência `consensus`, que é o teto para fontes de Tier 2.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `gs1-gtin` | GS1, "How to calculate a check digit manually" (página de serviços da GS1; texto lido da página renderizada) | 2 | Tabela de formatos de ID Key (GTIN-8, 12, 13, 14); passos 1 a 3; exemplo GTIN-13 | read | É a página da calculadora, não a especificação geral. Traz o exemplo `6291041500213` com soma 57 e dígito 3 |

O que a fonte **não** resolve: a estrutura interna do GTIN (prefixo da empresa, referência do item, dígito indicador do GTIN-14). A página não define esses campos, e este documento não os usa.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `gtin.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `gtin.getInfo` | inspect | `(value: string) -> Record` | nenhuma | `invalid_input`, `invalid_check_digit` |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 e C-NORM-8. C-NORM-5 não se aplica (só dígitos).
- Separadores (C-NORM-3): só o espaço ASCII, em qualquer posição. Hífen, ponto e barra são caracteres inválidos.
- Alfabeto: dígitos ASCII `0`-`9`.
- Tamanhos aceitos: 8, 12, 13 e 14 (`gtin.R1`). Sem preenchimento (C-NORM-7).
- Forma canônica: os dígitos, sem separadores. Exemplo: `6291041500213`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `gtin.R1` | Depois da normalização, o valor tem 8, 12, 13 ou 14 dígitos ASCII. Outros tamanhos são inválidos, inclusive 9, 10 e 11 | all | `gs1-gtin` (tabela de formatos de ID Key) | consensus | read |
| `gtin.R2` | Os pesos contam da direita para a esquerda, sem contar o dígito verificador. O dígito mais próximo do verificador tem peso 3. O próximo tem peso 1, e assim por diante, alternando | getInfo, isValid | `gs1-gtin` (passo 1, "x3 x1") | consensus | read |
| `gtin.R3` | S = soma dos dígitos de dados vezes seus pesos (R2). Dígito verificador = (10 − S mod 10) mod 10. Se S mod 10 é 0, o dígito é 0, e não 10 | getInfo, isValid | `gs1-gtin` (passos 2 e 3) | consensus | read |
| `gtin.R4` | `isValid` devolve `true` quando R1 vale e o último dígito é igual ao dígito de R3. Caso contrário devolve `false` | isValid | R1 a R3 | convention | n/a |
| `gtin.R5` | `getInfo` devolve um registro com `type` ("GTIN-8", "GTIN-12", "GTIN-13" ou "GTIN-14"), `value` (forma canônica) e `checkDigit`. Se o tamanho está errado (R1), levanta `invalid_input`. Se o tamanho está certo e o dígito não bate (R3), levanta `invalid_check_digit` | getInfo | R1, R3; C-ERR-1 | convention | n/a |
| `gtin.R6` | Só o tamanho e o dígito verificador são conferidos. O prefixo GS1 e a referência do item não são lidos | all | `gs1-gtin` (o que a fonte não define) | convention | n/a |

Pesos por tamanho (da direita para a esquerda, R2). Os pesos começam sempre pelo 3 do lado do dígito verificador:

| Tamanho | Dados (sem o verificador) | Pesos da esquerda para a direita |
|---|---|---|
| GTIN-8 | 7 | 3, 1, 3, 1, 3, 1, 3 |
| GTIN-12 | 11 | 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3 |
| GTIN-13 | 12 | 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3 |
| GTIN-14 | 13 | 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3 |

Exemplo trabalhado (GTIN-13 `6291041500213`, o exemplo da própria GS1):

- Dados: `629104150021`. Pesos (R2): 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3.
- Produtos: 6×1 = 6; 2×3 = 6; 9×1 = 9; 1×3 = 3; 0×1 = 0; 4×3 = 12; 1×1 = 1; 5×3 = 15; 0×1 = 0; 0×3 = 0; 2×1 = 2; 1×3 = 3.
- S = 57. S mod 10 = 7. Dígito = 10 − 7 = 3 (R3). O último dígito do valor é 3, então vale R4.

Exemplo trabalhado (GTIN-8 `73513537`):

- Dados: `7351353`. Pesos: 3, 1, 3, 1, 3, 1, 3.
- Produtos: 21, 3, 15, 1, 9, 5, 9. S = 63. Dígito = 10 − 3 = 7.

Exemplo de caso zero (GTIN-8 `50000050`):

- Dados: `5000005`. Pesos: 3, 1, 3, 1, 3, 1, 3. Produtos: 15, 0, 0, 0, 0, 0, 15. S = 30. S mod 10 = 0, então o dígito é 0, e não 10.

## Casos de borda

- `""` e `"   "`: `isValid` false; `getInfo` levanta `invalid_input` (R1). Convenção.
- `"1234567"` (7 dígitos) e `"36000291452"` (11 dígitos): inválidos (R1). Não existe GTIN de 7, 9, 10 ou 11 dígitos.
- `"036000291452"`: válido. O zero à esquerda é significativo (C-NORM-1), e este é um GTIN-12 de 12 dígitos.
- `"04006381333931"` (GTIN-14 com zero à esquerda) e `"4006381333931"` (GTIN-13): ambos válidos. Pôr zero à esquerda não muda o dígito, porque os pesos do GTIN-14 começam pelo 3 do lado direito (R2).
- `"4 006 381 333 931"`: válido. O espaço é separador (C-NORM-3, R1 vale depois da limpeza).
- `"4006-381-333931"`: inválido. Hífen não é separador de GTIN (C-NORM-3).
- `"４００６３８１３３３９３１"` (dígitos de largura cheia): inválido (C-NORM-4).
- `"00000000"`: válido, porque a soma é 0 e o dígito é 0 (R3). Nenhuma regra rejeita um GTIN só de zeros. Convenção.
- `"6291041500214"`: dígito errado (deveria ser 3). `isValid` false (R4). `getInfo` levanta `invalid_check_digit` (R5).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `73513537` | isValid | true | R1-R4 | derived | calculado de R2 e R3 |
| `036000291452` | isValid | true | R1-R4 | derived | calculado de R2 e R3 |
| `6291041500213` | isValid | true | R1-R4 | secondary | `gs1-gtin` (exemplo, soma 57, dígito 3) |
| `4006381333931` | isValid | true | R1-R4 | derived | calculado de R2 e R3 |
| `10614141000415` | isValid | true | R1-R4 | derived | GTIN-14, calculado de R2 e R3 |
| `50000050` | isValid | true | R3 | derived | soma 30, dígito 0 |
| `6291041500214` | isValid | false | R3, R4 | derived | dígito deveria ser 3 |
| `73513538` | isValid | false | R3, R4 | derived | dígito deveria ser 7 |
| `6291041500213` | getInfo | `{type: "GTIN-13", value: "6291041500213", checkDigit: "3"}` | R5 | secondary | `gs1-gtin` (exemplo) |
| `6291041500214` | getInfo | `invalid_check_digit` | R5 | derived | dígito deveria ser 3 |
| `1234567` | isValid | false | R1 | convention | C-NORM-7 |

Propriedade (C-SIG-3): para todo `x` com `getInfo(x)` válido, `getInfo(x).value` é a forma canônica de `x`.

## Pontos em aberto

1. **Especificação GS1 não lida.** A regra de pesos vem da página de cálculo (Tier 2). Próximo passo: ler a GS1 General Specifications e confirmar os pesos de GTIN-8, 12 e 14.
2. **Dígito indicador do GTIN-14** não é conferido. Nenhuma fonte lida define o uso dele.
3. **Prefixo da empresa GS1** não é conferido. A faixa de prefixos é uma tabela da GS1 que não está arquivada.
4. **Proveniência máxima `consensus`.** A GS1 não é órgão do governo, então nenhuma regra deste domínio pode ser `official` (C-PROV-1).
