# CFOP (`cfop`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `cfop.format` (official, read), `cfop.get` (official, read), `cfop.isValid` (official, read), `cfop.parse` (official, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CFOP (Código Fiscal de Operações e Prestações) tem 4 dígitos, escritos como `X.XXX`. Diz a natureza de uma operação ou prestação nas notas fiscais e nos livros. O primeiro dígito é o grupo: 1, 2 e 3 são entradas (dentro do Estado, de outros Estados e do exterior); 5, 6 e 7 são saídas (para o Estado, para outros Estados e para o exterior). A lista não tem grupo 4, 8 nem 9. A tabela é o Anexo II do Convênio s/nº de 15/12/1970, consolidado pelo CONFAZ.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `confaz-cfop-1-6-24` | CFOP, Anexo II do Convênio s/nº de 15/12/1970, página consolidada `cfop_cvsn_1-6.24` | 1 | Anexo II (grupos `X.000` e códigos); notas de alteração: Ajuste SINIEF 03/24 (efeitos a partir de 01.06.24) e Ajuste SINIEF 39/25 (efeitos a partir de 01.02.26) | read | Lida no texto arquivado: 695 códigos distintos em 696 linhas (o `7.667` aparece com duas redações). A página não tem data. Tem o histórico; vale a última redação de cada código |
| `confaz-cvsn-1970` | Convênio s/nº de 15/12/1970 (consolidado), art. 5 | 1 | art. 5 | read | O art. 5 manda ler o CFOP com as Normas Explicativas. A tabela de CFOP não está no texto arquivado: lá só há o cabeçalho e o histórico do Anexo II |

O que as fontes **não** resolvem: a data de atualização da página, e se houve alteração depois do Ajuste SINIEF 39/25. A página arquivada é a fonte da tabela, não a norma que a criou.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cfop.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `cfop.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cfop.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cfop.get` | lookup | `(value: string) -> Cfop \| none` | nenhuma | nenhum (retorna `none`) |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-7. C-NORM-5 não se aplica (só dígitos).
- Separadores (C-NORM-3): o ponto `.` e o espaço ASCII, em qualquer posição.
- Alfabeto: 4 dígitos ASCII.
- Forma canônica: `5102`. Máscara de exibição: `5.102`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cfop.R1` | Depois da normalização, o valor tem 4 dígitos ASCII | all | `confaz-cfop-1-6-24` (Anexo II, códigos `X.XXX`); C-NORM-7 | official | read |
| `cfop.R2` | Os separadores são o ponto e o espaço ASCII, em qualquer posição. Qualquer outro caractere torna o valor inválido | all | C-NORM-3 | convention | n/a |
| `cfop.R3` | Um valor é válido quando, depois de R1 e R2, é um dos 619 códigos da tabela, com nota de código ("Classificam-se neste código"). As 76 linhas de grupo (por exemplo `1.100` e `5.900`, com nota "Classificam-se neste grupo") não são códigos (DEC-112) | isValid, get | `confaz-cfop-1-6-24` (Anexo II, notas de cada linha) | official | read |
| `cfop.R4` | `get` devolve o registro do código: `code` na forma `X.XXX`, `description` (a redação em vigor), `direction` (`inbound` ou `outbound`, pelo primeiro dígito: 1, 2 e 3 entram; 5, 6 e 7 saem) e `destination` (`state`, `otherStates` ou `abroad`, pelo primeiro dígito: 1 e 5 para o Estado; 2 e 6 para outros Estados; 3 e 7 para o exterior). Devolve `none` quando R3 não vale (C-NULL-1) | get | `confaz-cfop-1-6-24` (títulos de grupo `1.000`, `2.000`, `3.000`, `5.000`, `6.000`, `7.000`) | official | read |
| `cfop.R5` | Quando um código tem duas redações, vale a em vigor. Hoje isso ocorre com o `7.667`: a redação do Ajuste SINIEF 39/25, a partir de 01.02.26, é "Saída de combustíveis ou lubrificantes a consumidor ou usuário final" | get | `confaz-cfop-1-6-24` (nota de alteração do `7.667`) | official | read |
| `cfop.R6` | `format` devolve `X.XXX` a partir de um valor que satisfaz R1 e R2. Não confere R3 (C-SIG-2) | format | `confaz-cfop-1-6-24` (forma de exibição); C-SIG-2 | official | read |
| `cfop.R7` | `parse` devolve a forma canônica (4 dígitos) de um valor que satisfaz R1 e R2. Não confere R3 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |

## Casos de borda

- `""` e `"   "`: `isValid` false; `format` e `parse` dão `invalid_input` (R1); `get` dá `none`. Convenção.
- `"5.102"`, `"5102"` e `" 5 102 "`: válidos. Os três dão a forma canônica `5102` (R2).
- `"1.100"`: inválido (R3). É linha de grupo: "Classificam-se neste grupo as operações para industrialização...". DEC-112.
- `"5.900"`: inválido (R3). Também é grupo.
- `"5.949"`: válido. É código ("Outra saída de mercadoria ou prestação de serviço não especificada"), embora a nota fale de "este grupo".
- `"1.255"`: válido (R3). A nota do código está na mesma linha do título.
- `"4.102"`: inválido. A lista não tem grupo 4 (R3).
- `"9.102"`: `parse` devolve `9102` (R7), porque a forma tem 4 dígitos. `isValid` é falso, porque a lista não tem grupo 9 (R3).
- `"5.99"` (3 dígitos) e `"5.9999"` (5 dígitos): inválidos (R1).
- `"５.１０２"` (dígitos de largura cheia): inválido (C-NORM-4).
- `"7.667"`: válido. `get` devolve a redação de 39/25 (R5).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `5.102` | isValid | true | R1 a R3 | official | `confaz-cfop-1-6-24` (código, "Venda de mercadoria adquirida ou recebida de terceiros...") |
| `1.101` | isValid | true | R3 | official | `confaz-cfop-1-6-24` ("Compra para industrialização ou produção rural.") |
| `5.949` | isValid | true | R3 | official | `confaz-cfop-1-6-24` (código, nota com "este grupo") |
| `1.255` | isValid | true | R3 | official | `confaz-cfop-1-6-24` (código, nota na mesma linha) |
| `1.100` | isValid | false | R3 | official | `confaz-cfop-1-6-24` (grupo) |
| `5.900` | isValid | false | R3 | official | `confaz-cfop-1-6-24` (grupo) |
| `7.667` | get | `Saída de combustíveis ou lubrificantes a consumidor ou usuário final.`, saída para o exterior | R4, R5 | official | `confaz-cfop-1-6-24` (redação de 39/25) |
| `5102` | isValid | true | R2, R3 | derived | forma canônica de `5.102` |
| `5102` | format | `5.102` | R6 | official | `confaz-cfop-1-6-24` (forma de exibição) |
| `4.102` | isValid | false | R1, R3 | derived | sem grupo 4 |
| `5.99` | isValid | false | R1 | derived | 3 dígitos |
| `9.102` | parse | `9102` | R7 | derived | parse confere só a forma de 4 dígitos. A tabela não entra (ponto em aberto 2) |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **Grupos** (DEC-112). A tabela tem 76 linhas de grupo, como `1.000`, `1.100` e `5.900`, que a própria nota chama de grupo. A recomendação é que `isValid` e `get` as tratem como não válidas. A alternativa é aceitar as 695 linhas. A decisão muda o resultado de 76 valores.
2. **Primeiro dígito e forma** (R7). `parse` confere só a forma (4 dígitos), não o grupo. Assim `9102` vira `9.102` em `format` sem erro, e `isValid` recusa. Se a decisão for recusar já em `parse`, a regra muda para `invalid_input`.
3. **Data da tabela.** A página não tem data. Os ajustes posteriores ao 39/25 não foram conferidos. Próximo passo: ver se há ajuste de 2026 depois de 01.02.26.
4. **Alterações fora da página.** As descrições valem como estão na página arquivada. Se uma norma alterou uma descrição e a página não a mostra, essa alteração não entra.
