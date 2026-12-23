# Passaporte Brasileiro (`passport`)

> Catálogo (gerado, não editar): família `legal-and-registries` · `passport.format` (consensus, read), `passport.generate` (consensus, read), `passport.isValid` (consensus, read), `passport.parse` (consensus, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O número do passaporte brasileiro é o número impresso na caderneta, perto do código de barras da página de assinatura. A Polícia Federal emite o passaporte. O número tem duas letras, chamadas de série, seguidas de seis dígitos. Ele muda a cada emissão, porque é gerado quando a Casa da Moeda personaliza a caderneta. O número isolado não tem dígito verificador. A verificação matemática existe só no MRZ (zona de leitura óptica) do padrão ICAO, e este documento não a faz (DEC-60).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `pf-faq-passaporte` | Polícia Federal, perguntas frequentes sobre o passaporte: "Número do passaporte: onde fica e outras informações" | 1 | Resposta sobre o número: "composto por duas letras ... e por seis dígitos subsequentes" | read | Diz a estrutura e o exemplo `CS265436`. Não diz quais letras são usadas como série, nem se há dígito verificador |
| `dr-a13` | Compilação secundária de pesquisa (dez. 2026), seção A13 (passaporte) | 2 | Seção A13: regex `^[A-Z]{2}\d{6}$`; "não possui dígito verificador"; MRZ ICAO | read | Cita documentação técnica secundária. Conferida por consistência interna, não como autoridade |

O que as fontes **não** resolvem: as letras de série válidas. A FAQ não lista as séries, e `dr-a13` aceita qualquer letra de A a Z. Também não resolvem o formato futuro, se a Polícia Federal mudar a numeração.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `passport.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `passport.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `passport.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `passport.generate` | generate | `() -> string` | nenhuma | nenhum |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-5 e C-NORM-7.
- Separadores (C-NORM-3): só o espaço ASCII, em qualquer posição. Hífen e barra são caracteres inválidos.
- Caixa (C-NORM-5): letras ASCII `a`-`z` viram maiúsculas antes das outras checagens. `fh123456` vira `FH123456`.
- Alfabeto: letras ASCII `A`-`Z` nas duas primeiras posições e dígitos ASCII `0`-`9` nas seis últimas.
- Tamanho: exatamente 8 caracteres depois da normalização. Sem preenchimento (C-NORM-7).
- Forma canônica: 8 caracteres, sem espaços, em maiúsculas. Exemplo: `FH123456`. Não há máscara de exibição (a caderneta imprime o número sem separador).

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `passport.R1` | Depois da normalização, o número tem 8 caracteres, com seis dígitos nas posições 3 a 8. Outros tamanhos e outras posições de dígito são inválidos | all | `pf-faq-passaporte` (resposta sobre o número: "duas letras ... seis dígitos") | official | read |
| `passport.R2` | Só se R1 vale: as letras nas posições 1 e 2 são ASCII `A` a `Z`. Qualquer outro caractere nessas posições (símbolo, quebra de linha, dígito, letra acentuada) dá R2 | all | `dr-a13` (seção A13: `^[A-Z]{2}\d{6}$`) | consensus | read |
| `passport.R3` | O número não tem dígito verificador. Por isso nenhuma conta de dígito é feita sobre ele | all | `dr-a13` (seção A13: "não possui dígito verificador") | consensus | read |
| `passport.R4` | O checksum do MRZ (padrão ICAO) não é conferido. Ele precisa do MRZ completo, que esta biblioteca não recebe (DEC-60) | all | `dr-a13` (seção A13: MRZ) | convention | n/a |
| `passport.R5` | `format` e `parse` devolvem a forma canônica de 8 caracteres quando R1 e R2 valem | format, parse | C-NORM-6; C-SIG-2 | convention | n/a |
| `passport.R6` | `isValid` devolve `true` quando R1 e R2 valem, e `false` caso contrário | isValid | R1, R2; C-SIG-1 | convention | n/a |
| `passport.R7` | `generate` sorteia duas letras de `A` a `Z` e seis dígitos. O valor gerado sempre passa em `isValid` | generate | R1, R2, R6 | convention | n/a |

Ordem das regras: as regras são conferidas na ordem de número, e a primeira que falha é a reportada. Por isso `FH12345A` dá `passport.R1`, como no exemplo da fonte, e `F123456` dá `passport.R1` mesmo com R2 também falhando.

## Casos de borda

- `""` e `"   "`: `isValid` false; `format` e `parse` levantam `invalid_input` (R1). Convenção.
- `"AB 123456"`: válido. O espaço é separador (C-NORM-3), e o valor fica `AB123456`.
- `"AB-123456"`: inválido. Hífen não é separador de passaporte (C-NORM-3).
- `"F1234567"`: inválido (R2). Só uma letra, e a segunda posição é um dígito.
- `"1H123456"`: inválido (R2). Dígito no lugar da primeira letra.
- `"ÉH123456"`: inválido (R2). Só ASCII entra (C-NORM-5).
- `"FH12345"` e `"FH1234567"`: inválidos (R1).
- `"OO000000"`: válido. O `O` é letra ASCII, e a regra R2 não exclui letras. Se a Polícia Federal excluir alguma letra de série, R2 muda como versão menor (C-VER-2).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `CS265436` | isValid | true | R1, R2, R6 | official | `pf-faq-passaporte` (exemplo da própria FAQ) |
| `FH123456` | isValid | true | R1, R2, R6 | secondary | `dr-a13` (exemplo da seção A13) |
| `fh123456` | isValid | true | R2, R6 | derived | caixa alta por C-NORM-5 |
| `FH 123456` | parse | `FH123456` | R5 | derived | espaço é separador (C-NORM-3) |
| `FH123456` | format | `FH123456` | R5 | derived | forma canônica |
| `FH12345` | isValid | false | R1 | derived | 5 dígitos |
| `F1234567` | isValid | false | R2 | derived | uma letra só |
| `1H123456` | isValid | false | R2 | derived | dígito na primeira posição |
| `FH12345A` | isValid | false | R1 | derived | letra no fim |
| `F123456` | isValid | false | R1 | derived | R1 antes de R2 (R2 também falha) |
| `FH123456` | generate | qualquer valor que passa em `isValid` | R7 | convention | propriedade: `isValid(generate())` é sempre `true` |

Propriedade (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **Letras de série.** R2 aceita `A` a `Z` inteiro, como `dr-a13`. A FAQ lida não lista as séries. Próximo passo: achar uma fonte da Polícia Federal que liste as séries em uso.
2. **Checksum do MRZ** (R4). Fica fora da biblioteca até existir uma função que receba o MRZ completo.
3. **Mudança de numeração.** Se a Polícia Federal mudar o formato, R1 muda como versão menor (C-VER-2). A regra vale para o número da caderneta, não para o número do MRZ.
