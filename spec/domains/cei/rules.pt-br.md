# CEI (`cei`)

> Catálogo (gerado, não editar): família `check-digit-documents` · `cei.format` (consensus, cited, ainda sem contrato), `cei.isValid` (consensus, cited, ainda sem contrato), `cei.parse` (consensus, cited, ainda sem contrato)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CEI (Cadastro Específico do INSS) é o cadastro de obras e de pessoas que não têm CNPJ mas exercem atividade econômica na construção civil. Tem 12 dígitos, exibidos como `XX.XXX.XXXXX/XX`. A IN RFB 1.828/2018 (art. 23) mantém o CEI em uso ao lado do CAEPF durante a transição, e o CNO passou a receber as obras da construção civil (ver `cno`). O número de 12 dígitos e o seu dígito verificador são os mesmos do CNO (`dr-a8`).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `in-rfb-1828-2018` | IN RFB 1.828/2018 (CAEPF), alterada pela IN RFB 1.907/2019 | 1 | art. 23 | read | Cita o CEI só para a coexistência com o CAEPF. Não traz formato de número nem regra de dígito verificador |
| `dr-a8` | Compilação secundária de pesquisa (dez. 2026), seção A8 (CAEPF, CEI, CNO) | 2 | Seção A8, parte CEI / CNO migrado | cited | Traz os pesos, o passo dezena-mais-unidade e três exemplos verificados. Consenso de Tier 2. Conferida por consistência interna, não como autoridade |

O que as fontes **não** resolvem: nenhum texto de Tier 1 que lemos informa o formato do número do CEI nem o seu dígito verificador. O dígito verificador é o consenso de Tier 2 de `dr-a8` (DEC-60). O rótulo `official` espera um texto da Receita que o informe.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `cei.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `cei.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cei.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |

## Normalização

- Valem C-NORM-1, C-NORM-4, C-NORM-6 e C-NORM-7. C-NORM-5 não se aplica (só dígitos).
- Separadores (C-NORM-3): `.`, `/`, `-` e espaço ASCII, em qualquer posição, quantas vezes for.
- Alfabeto: somente dígitos ASCII `0`-`9`.
- Tamanho: exatamente 12 após a normalização. Sem preenchimento.
- Forma canônica: 12 dígitos, `212345678916`.
- Máscara de exibição: `XX.XXX.XXXXX/XX`, com `X` representando um dígito.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cei.R1` | Depois da normalização, o valor tem exatamente 12 dígitos ASCII | all | `dr-a8` (A8, 12 dígitos); C-NORM-7 | consensus | cited |
| `cei.R2` | Os separadores são `.`, `/`, `-` e espaço, em qualquer posição. Qualquer outro caractere torna o valor inválido | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `cei.R3` | Dígito verificador: pesos 7,4,1,8,5,2,1,6,3,7,4 nas posições 1-11; s = Σ; t = (dígito das dezenas de s) + (dígito das unidades de s); dv = (10 − (t mod 10)) mod 10. A posição 12 tem de ser igual a dv | isValid | `dr-a8` (A8, CEI / CNO migrado) | consensus | cited |
| `cei.R4` | `format` devolve `XX.XXX.XXXXX/XX` a partir de um valor que satisfaz R1 e R2. Não confere R3 (C-SIG-2) | format | `dr-a8` (A8, máscara); C-SIG-2 | consensus | cited |
| `cei.R5` | `parse` devolve a forma canônica de um valor que satisfaz R1 e R2. Não confere R3 | parse | C-NORM-6, C-SIG-2 | convention | n/a |

Exemplo trabalhado (`212345678916`, de `dr-a8`):

- R3: 2·7 + 1·4 + 2·1 + 3·8 + 4·5 + 5·2 + 6·1 + 7·6 + 8·3 + 9·7 + 1·4 = 213. s = 213: dezena 1, unidade 3, t = 4. dv = (10 − 4) mod 10 = 6. A posição 12 é `6`: válido.

## Casos de borda

- `""` e `"   "`: `isValid` false; `format` e `parse` geram `invalid_input` (R1). Convenção.
- `"212345678916"`, `"21.234.56789/16"`, `" 21 234 567 891 6 "`: todos normalizam para `212345678916` e são válidos (R2, R3). Convenção, C-NORM-3.
- `"21234567891"` (11 dígitos) e `"2123456789160"` (13 dígitos): inválidos (R1). Sem preenchimento.
- `"212345678917"`: dígito verificador errado. `isValid` false (R3). `format` ainda devolve `21.234.56789/17` (R4), só forma.
- `"100000000030"`: s = 19, t = 1 + 9 = 10, t mod 10 = 0, então dv = 0 (R3). Válido. O ramo `dv = 0` ocorre quando `t` é múltiplo de 10.
- `"212345678916"` com letra, por exemplo `"2123456789A6"`: inválido (R2). Convenção.
- Dígitos de largura cheia ou dígitos arábico-indianos: inválidos (C-NORM-4).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `212345678916` | isValid | true | R1, R2, R3 | secondary | `dr-a8` (A8, s = 213, dv = 6) |
| `110000000014` | isValid | true | R3 | secondary | `dr-a8` (A8, s = 15, dv = 4) |
| `512345678907` | isValid | true | R3 | secondary | `dr-a8` (A8, s = 230, dv = 7) |
| `100000000030` | isValid | true | R3 (t = 10, dv = 0) | derived | calculado de R3 |
| `212345678917` | isValid | false | R3 | derived | dígito esperado 6 |
| `21234567891` | isValid | false | R1 | convention | C-NORM-7 |
| `212345678916` | format | `21.234.56789/16` | R4 | derived | só máscara |
| `21.234.56789/16` | parse | `212345678916` | R5 | convention | C-NORM-6 |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **Texto de Tier 1.** O formato do número do CEI e o seu dígito verificador (R3) apoiam-se só em `dr-a8`. A IN RFB 1.828/2018 não os informa. Até que um texto de Tier 1 os informe, a função é `consensus` e não pode ser rotulada `official`. Bloqueia só o rótulo `official`, não o envio.
2. **Regra compartilhada com o CNO.** `cei` e `cno` usam o mesmo R3. Uma mudança em um tem de mudar o outro, por isso os dois documentos andam juntos.
3. **Escopo.** O CEI segue em uso só durante a transição do art. 23 da IN RFB 1.828/2018. Não se confere aqui se um CEI emitido antes dessa data ainda circula.
