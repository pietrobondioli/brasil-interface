# CNO (`cno`)

> Catálogo (gerado, não editar): família `check-digit-documents` · `cno.format` (consensus, cited, ainda sem contrato), `cno.isValid` (consensus, cited, ainda sem contrato), `cno.parse` (official, read, ainda sem contrato)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CNO (Cadastro Nacional de Obras) é o cadastro da Receita Federal das obras de construção civil e das pessoas responsáveis por elas. Um número de CNO identifica uma obra. Tem 12 dígitos, exibidos como `XX.XXX.XXXXX/XX`. O CNO substituiu o CEI para as obras (IN RFB 1.845/2018, revogada pela IN RFB 2.061/2021). O número de 12 dígitos e o seu dígito verificador são mantidos do CEI (`dr-a8`).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `serpro-cno` | Documentação do Serpro do Cadastro Nacional de Obras (Cadastro Compartilhado da Receita Federal) | 1 | campo `cno` | read | Campo `cno`, "Número de inscrição da obra", tamanho 12. Dá só o tamanho, sem dígito verificador e sem máscara |
| `in-rfb-2061-2021` | IN RFB 2.061/2021 (CNO) | 1 | não lida | missing | Revoga a IN RFB 1.845/2018. O texto não está em `spec/evidence`: a página de normas da Receita é um aplicativo que o curl não renderiza, e a cópia do DOU não estava acessível. Há cópias secundárias, que não foram usadas. Bloqueada: precisa que Pietro ou o Brave salve o texto |
| `dr-a8` | Compilação secundária de pesquisa (dez. 2026), seção A8 (CAEPF, CEI, CNO) | 2 | Seção A8, parte CEI / CNO migrado | cited | Traz os pesos, o passo dezena-mais-unidade e três exemplos verificados, e diz que o CNO mantém o número e o dígito verificador do CEI. Consenso de Tier 2. Conferida por consistência interna, não como autoridade |

O que as fontes **não** resolvem: a IN RFB 2.061/2021 é a norma que rege o CNO, e não a lemos. Por isso nenhuma regra abaixo se apoia nela. O dígito verificador é o consenso de Tier 2 de `dr-a8` (DEC-60). O rótulo `official` para o dígito verificador espera a IN RFB 2.061/2021 ou outro texto da Receita que o informe.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `cno.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `cno.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cno.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |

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
| `cno.R1` | Depois da normalização, o valor tem exatamente 12 dígitos ASCII | all | `serpro-cno` (campo `cno`, tamanho 12); C-NORM-7 | official | read |
| `cno.R2` | Os separadores são `.`, `/`, `-` e espaço, em qualquer posição. Qualquer outro caractere torna o valor inválido | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `cno.R3` | Dígito verificador: pesos 7,4,1,8,5,2,1,6,3,7,4 nas posições 1-11; s = Σ; t = (dígito das dezenas de s) + (dígito das unidades de s); dv = (10 − (t mod 10)) mod 10. A posição 12 tem de ser igual a dv | isValid | `dr-a8` (A8, CEI / CNO migrado); IN RFB 2.061/2021 não lida | consensus | cited |
| `cno.R4` | `format` devolve `XX.XXX.XXXXX/XX` a partir de um valor que satisfaz R1 e R2. Não confere R3 (C-SIG-2) | format | `dr-a8` (A8, máscara); C-SIG-2 | consensus | cited |
| `cno.R5` | `parse` devolve a forma canônica de um valor que satisfaz R1 e R2. Não confere R3 | parse | C-NORM-6, C-SIG-2 | convention | n/a |

Exemplo trabalhado (`212345678916`, de `dr-a8`):

- R3: 2·7 + 1·4 + 2·1 + 3·8 + 4·5 + 5·2 + 6·1 + 7·6 + 8·3 + 9·7 + 1·4 = 213. s = 213: dezena 1, unidade 3, t = 4. dv = (10 − 4) mod 10 = 6. A posição 12 é `6`: válido.

## Casos de borda

- `""` e `"   "`: `isValid` false; `format` e `parse` geram `invalid_input` (R1). Convenção.
- `"212345678916"`, `"21.234.56789/16"`, `" 21 234 567 891 6 "`: todos normalizam para `212345678916` e são válidos (R2, R3). Convenção, C-NORM-3.
- `"21234567891"` (11 dígitos) e `"2123456789160"` (13 dígitos): inválidos (R1). Sem preenchimento.
- `"212345678917"`: dígito verificador errado. `isValid` false (R3). `format` ainda devolve `21.234.56789/17` (R4), só forma.
- `"100000000030"`: s = 19, t = 10, t mod 10 = 0, então dv = 0 (R3). Válido.
- `"2123456789A6"`: uma letra. Inválido (R2). Convenção. O CNO não tem letras.
- Dígitos de largura cheia ou arábico-indianos: inválidos (C-NORM-4).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `212345678916` | isValid | true | R1, R2, R3 | secondary | `dr-a8` (A8, s = 213, dv = 6) |
| `110000000014` | isValid | true | R3 | secondary | `dr-a8` (A8, s = 15, dv = 4) |
| `512345678907` | isValid | true | R3 | secondary | `dr-a8` (A8, s = 230, dv = 7) |
| `100000000030` | isValid | true | R3 (t = 10, dv = 0) | derived | calculado de R3 |
| `212345678917` | isValid | false | R3 | derived | dígito esperado 6 |
| `21234567891` | isValid | false | R1 | official | `serpro-cno` (tamanho 12) |
| `212345678916` | format | `21.234.56789/16` | R4 | derived | só máscara |
| `21.234.56789/16` | parse | `212345678916` | R5 | convention | C-NORM-6 |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **IN RFB 2.061/2021 não lida.** É a norma que rege o CNO. Até que o texto seja arquivado e lido, R3 não pode ser rotulado `official`. Este é o primeiro item a fechar antes do PR de implementação do Wave 2 para `cno` (ver a nota de URL bloqueada na tabela de Fontes).
2. **Regra compartilhada com o CEI.** `cno` e `cei` usam o mesmo R3. Uma mudança em um tem de mudar o outro.
3. **`cnoVinculado`** (o CNO vinculado a um adquirente, na mesma lista de campos do Serpro, tamanho 12) não é função separada na v1.0 e não é conferido aqui.
