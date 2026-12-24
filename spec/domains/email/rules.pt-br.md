# E-mail (`email`)

> Catálogo (gerado, não editar): família `contact` · `email.isValid` (consensus, read)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

Um endereço de e-mail como texto: parte local, um `@` e um domínio. Nenhum órgão do governo emite nem define endereço de e-mail, então não há regra oficial (DEC-60). Adotamos a definição "valid e-mail address" do WHATWG (DEC-46), que é a sintaxe que o HTML usa em `<input type="email">`. A checagem é só de sintaxe. Não testa se o domínio existe nem se a caixa postal existe.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `whatwg-html-email` | WHATWG HTML Living Standard, "valid e-mail address" | 2 | `https://html.spec.whatwg.org/multipage/input.html#valid-e-mail-address`, lido em 20/12/2026 | read | A única fonte das regras abaixo. Não é fonte do governo. A definição é uma gramática ABNF mais uma expressão regular. Lemos um resumo da página, então a expressão regular precisa ser conferida com a página antes de a especificação ser final (Ponto em aberto 1). A página não põe limite de tamanho total. O limite de 63 caracteres por rótulo é citado à RFC 1034 seção 3.5, no comentário da gramática. |
| `ietf-rfc5322` | IETF RFC 5322, seções 3.2.3 e 3.4.1 | 2 | `https://www.rfc-editor.org/rfc/rfc5322` | não usada | Buscada em 19/05/2026. Nenhuma regra a usa: a DEC-46 escolhe o WHATWG. Sua gramática `addr-spec` é mais ampla (strings entre aspas, comentários, dobras). |

O que as fontes **não** resolvem: um limite de tamanho total (a RFC 5321 dá 64 caracteres para a parte local e 254 para o endereço; não lemos a RFC 5321), endereços IDN e Unicode (Ponto em aberto 3), e se um ponto pode começar, terminar ou se repetir na parte local (o WHATWG diz que sim; a RFC 5322 diz que não).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `email.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

## Normalização

- C-NORM-8 (teto de 256, R2) vale antes de tudo e conta o valor bruto. Depois vem o trim (C-NORM-2, R1).
- C-NORM-3 não vale: não há conjunto de separadores. Espaços e outros caracteres tornam o valor inválido.
- Caixa: a fonte não define regra de caixa. A expressão regular aceita as duas (C-NORM-5, R7). Nada vira minúsculo.
- Tamanho: sem preenchimento. Limite C-NORM-8 de 256 pontos de código Unicode, contados antes do trim (R2).
- Forma canônica: nenhuma. A função devolve só verdadeiro ou falso. Não existe `format` nem `parse` para este domínio.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `email.R1` | O valor é aparado (C-NORM-2) depois do teto de R2 e antes de qualquer outra checagem. A limpeza de campo de entrada do WHATWG também tira espaços ASCII do início e do fim, mas isso não faz parte da definição de validade | isValid | C-NORM-2 | convention | n/a |
| `email.R2` | Valor bruto com mais de 256 pontos de código Unicode é `false`, sem mais nada. A conta é feita antes do trim (C-NORM-8) | isValid | C-NORM-8 | convention | n/a |
| `email.R3` | O valor é válido quando casa com a produção `email` do WHATWG: um `@`, uma parte local de um ou mais caracteres de `atext` ou `.`, e um domínio de um ou mais rótulos unidos por `.`. Expressão regular como na fonte, com a crase e a barra vertical da classe escritas como `\x60` e `\x7C`: `^[a-zA-Z0-9.!#$%&'*+/=?^_\x60{\x7C}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$` | isValid | `whatwg-html-email`, "valid e-mail address" | consensus | read |
| `email.R4` | Cada rótulo do domínio tem de 1 a 63 caracteres: letras, dígitos e hífens ASCII, sem começar nem terminar com hífen | isValid | `whatwg-html-email` (gramática; 63 pela RFC 1034 seção 3.5, como citada lá) | consensus | read |
| `email.R5` | O domínio pode ser um rótulo só (`a@b`, `user@localhost`) ou só dígitos (`user@192.168.0.1`). Não há checagem do domínio de topo | isValid | `whatwg-html-email` (sem regra de TLD) | consensus | read |
| `email.R6` | Pontos são permitidos em qualquer lugar da parte local: no início, no fim ou repetidos (`.a@example.com`, `a..b@example.com`). Segue a gramática do WHATWG `1*( atext / "." )`. A RFC 5322 proíbe (Ponto em aberto 2) | isValid | `whatwg-html-email` (gramática) | consensus | read |
| `email.R7` | Caixa não é significativa. Nada vira minúsculo, e `USER@EXAMPLE.COM` é válido | isValid | `whatwg-html-email` (a expressão aceita as duas caixas); C-NORM-5 (a fonte não tem regra de caixa) | convention | n/a |
| `email.R8` | Só caracteres ASCII são aceitos. Letras não ASCII na parte local ou no domínio tornam o valor inválido. Rótulos punycode (`xn--...`) passam, por serem ASCII. A prosa do WHATWG diz que o conjunto de caracteres é Unicode, mas a expressão regular é só ASCII. Seguimos a expressão (Ponto em aberto 3) | isValid | `whatwg-html-email` (expressão regular) | consensus | read |
| `email.R9` | Sem parte local entre aspas, sem endereço IP entre colchetes, sem espaços, sem segundo `@`. A gramática e a expressão impõem isso | isValid | `whatwg-html-email` | consensus | read |
| `email.R10` | `email.isValid` não recebe opções e não tem `mode` | isValid | DEC-60 (sem regra do governo); DEC-65 não lista modo para e-mail | convention | n/a |
| `email.R11` | Valor que não é texto, ou vazio, é `false` | isValid | C-SIG-1 | convention | n/a |
| `email.R12` | A checagem é só de sintaxe. Não consulta DNS, registros MX nem caixas postais | isValid | DEC-60 | convention | n/a |

Algoritmo (nesta ordem): se o valor bruto tiver mais de 256 pontos de código, falso (R2); aparar (R1); se o valor não tiver exatamente um `@`, falso (R9); conferir a parte local contra o conjunto de `atext` e pontos (R3, R6); conferir cada rótulo do domínio (R4, R5, R8); verdadeiro se todas as checagens passarem; senão, falso.

## Casos de borda

- `""` e `"   "`: `false` (R11, R1). Convenção.
- `"pietro@example.com"`: `true`. Endereço comum.
- `"a@b"`: `true`. Domínio de um rótulo só (R5). Estranho para o usuário, mas é o que a definição diz.
- `"user@192.168.0.1"`: `true` (R5). A expressão não separa IP de nome.
- `"user@localhost"`: `true` (R5).
- `".a@example.com"`, `"a.@example.com"`, `"a..b@example.com"`: `true` (R6). A RFC 5322 rejeitaria.
- `"user@-example.com"`, `"user@example-.com"`: `false` (R4).
- `"user@exa_mple.com"`: `false` (sublinhado não está no rótulo, R3).
- `"user name@example.com"`, `"user@ex ample.com"`: `false` (R9).
- `"\"a b\"@example.com"`: `false`, porque parte local entre aspas não é permitida (R9).
- `"user@@example.com"`, `"a@b@c"`: `false` (R9).
- `"user@example.com."`: `false`. O ponto final deixa um rótulo vazio.
- `"usuário@exemplo.com.br"`: `false` (R8). `"user@exemplo.com.br"`: `true`.
- `"USER@EXAMPLE.COM"`: `true` (R7).
- `"user@"` + 63 `a` + `".com"`: `true`. O mesmo com 64 `a`: `false` (R4).
- 100 `a` na parte local: `true`. O WHATWG não põe limite na parte local. O 64 da RFC 5321 não é aplicado (Ponto em aberto 4).
- `"user@example.com "` (espaço no fim): `true` depois do trim (R1). Sem o trim, `false`.
- Espaço no início antes de 256 caracteres válidos (257 no total): `false`. O teto conta o valor bruto (R2).
- 244 `a` + `"@example.com"` (256 caracteres): `true`. Com um caractere a mais: `false` (R2).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `pietro@example.com` | isValid | true | R3 | derived | calculado a partir da R3 |
| `a@b` | isValid | true | R3, R5 | derived | calculado a partir da R3, R5 |
| `a..b@example.com` | isValid | true | R6 | derived | calculado a partir da R6 |
| `.a@example.com` | isValid | true | R6 | derived | calculado a partir da R6 |
| `user@192.168.0.1` | isValid | true | R5 | derived | calculado a partir da R5 |
| `USER@EXAMPLE.COM` | isValid | true | R7 | derived | calculado a partir da R7 |
| `user@exemplo.com.br` | isValid | true | R3 | derived | calculado a partir da R3 |
| `user@-example.com` | isValid | false | R4 | derived | rótulo começa com hífen |
| `user@example-.com` | isValid | false | R4 | derived | rótulo termina com hífen |
| `user@exa_mple.com` | isValid | false | R3 | derived | sublinhado não é permitido |
| `user name@example.com` | isValid | false | R9 | derived | espaço |
| `"a b"@example.com` | isValid | false | R9 | derived | parte local entre aspas |
| `user@@example.com` | isValid | false | R9 | derived | dois `@` |
| `usuário@exemplo.com.br` | isValid | false | R8 | derived | letra não ASCII |
| `user@` + 63 `a` + `.com` | isValid | true | R4 | derived | rótulo de 63 caracteres |
| `user@` + 64 `a` + `.com` | isValid | false | R4 | derived | rótulo de 64 caracteres |
| `user@example.com ` (espaço no fim) | isValid | true | R1 | convention | trim antes da checagem (C-NORM-2) |
| `""` | isValid | false | R11 | convention | C-SIG-1 |
| 257 caracteres | isValid | false | R2 | convention | C-NORM-8 |

Os resultados derivados foram conferidos com a expressão da R3, contra o texto de `spec/evidence/whatwg-html-email.txt`. Nenhum divergiu.

## Pontos em aberto

1. **Expressão regular a conferir.** A expressão da R3 foi comparada caractere por caractere com o texto em `spec/evidence/whatwg-html-email.txt` (seção 4.10.5.1.5). É a mesma, a menos dos escapes `\/` e `\|` da sintaxe de regex literal e de tabela Markdown. Em aberto: conferir com a página viva antes de a especificação ser final. `whatwg-html-email` já está `read` em `sources.json`. WHATWG como regra do produto: DEC-46.
2. **Pontos na parte local (R6).** O WHATWG aceita `.a`, `a.` e `a..b`. A RFC 5322 não. Decidido pela DEC-46: seguir o WHATWG, então os pontos ficam. Custo: o `isValid` aceita alguns endereços que servidores de e-mail recusam.
3. **Unicode e IDN (R8).** Decidido pela DEC-46: só ASCII. Domínios IDN entram como punycode `xn--`, que é ASCII. Partes locais não ASCII (SMTPUTF8) ficam de fora.
4. **Limites de tamanho.** Decidido pela DEC-46: sem limite além do teto de 256 (R2, C-NORM-8). Não aplicados: o 64 (parte local) e o 254 (endereço) da RFC 5321, que não lemos. O único outro limite é o rótulo de 63 (R4).
5. **Trim (R1).** Convenção pela C-NORM-2. Em aberto: confirmar.
6. **Contraste com a chave de e-mail Pix (fora desta função).** A compilação secundária (`dr-a15`, seção Pix; Tier 2, citando o br-validators) dá a chave Pix de e-mail como minúscula, com máximo de 77 caracteres. É o domínio `pixKey`. O `email.isValid` não a aplica: não põe em minúsculas e não tem o teto de 77. O doc do `pixKey` precisa decidir.
7. **RFC 5322 do IETF.** Não usada. O id `ietf-rfc5322` já está em `sources.json` (status `read`, nota "not used by any rule"). Nenhuma regra o cita.
