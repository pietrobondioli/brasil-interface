# E-mail (`email`)

> Proveniência: **consensus** · Status da fonte: **read** · Família: `contact` · Catálogo: `email.isValid` · Status: ship (D9)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

Um endereço de e-mail como texto: parte local, um `@` e um domínio. Nenhum órgão do governo emite nem define endereço de e-mail, então não há regra oficial. Adotamos a definição "valid e-mail address" do WHATWG (D9), que é a sintaxe que o HTML usa em `<input type="email">`. A checagem é só de sintaxe. Não testa se o domínio existe nem se a caixa postal existe.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `whatwg-html-email` | WHATWG HTML Living Standard, "valid e-mail address" | 2 | `https://html.spec.whatwg.org/multipage/input.html#valid-e-mail-address`, lido em 20/12/2026 | read | A única fonte das regras abaixo. Não é fonte do governo. A definição é uma gramática ABNF mais uma expressão regular. Lemos por uma busca que resume a página, então a expressão regular precisa ser conferida com a página antes do freeze (Ponto em aberto 1). A página não põe limite de tamanho total. O limite de 63 caracteres por rótulo é citado à RFC 1034 seção 3.5, no comentário da gramática. |
| `ietf-rfc5322` (id proposto) | IETF RFC 5322, seções 3.2.3 e 3.4.1 | 2 | `https://www.rfc-editor.org/rfc/rfc5322` | não usada | Buscada pelo shard da Fase 1 em 19/05/2026 (`sources-4.md`, linha 54). Nenhuma regra a usa: a D9 escolhe o WHATWG. Sua gramática `addr-spec` é mais ampla (strings entre aspas, comentários, dobras). Não está em `sources.json`. |

O que as fontes **não** resolvem: um limite de tamanho total (a RFC 5321 dá 64 caracteres para a parte local e 254 para o endereço; não lemos a RFC 5321), endereços IDN e Unicode (Ponto em aberto 3), e se um ponto pode começar, terminar ou se repetir na parte local (o WHATWG diz que sim; a RFC 5322 diz que não).

Conflito de status da fonte: o catálogo diz `sourceStatus: read` para `email.isValid`. O `sources.json` diz `report` para `whatwg-html-email`. Agora temos uma leitura (20/12/2026). O `sources.json` precisa ser atualizado (não feito aqui).

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `email.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |

## Normalização

- C-NORM-2 (trim) vale antes de tudo (R1).
- C-NORM-3 não vale: não há conjunto de separadores. Espaços e outros caracteres tornam o valor inválido.
- Caixa: a fonte não define regra de caixa. A expressão regular aceita as duas (C-NORM-5, R7). Nada vira minúsculo.
- Tamanho: sem preenchimento. Limite C-NORM-8 de 256 caracteres (R2).
- Forma canônica: nenhuma. A função devolve só verdadeiro ou falso. Não existe `format` nem `parse` para este domínio.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `email.R1` | O valor é aparado (C-NORM-2) antes de qualquer outra checagem. A limpeza de campo de entrada do WHATWG também tira espaços ASCII do início e do fim, mas isso não faz parte da definição de validade | isValid | C-NORM-2 | convention | n/a |
| `email.R2` | Valor bruto com mais de 256 caracteres é `false`, sem mais nada | isValid | C-NORM-8 | convention | n/a |
| `email.R3` | O valor é válido quando casa com a produção `email` do WHATWG: um `@`, uma parte local de um ou mais caracteres de `atext` ou `.`, e um domínio de um ou mais rótulos unidos por `.`. Expressão regular como na fonte: `^[a-zA-Z0-9.!#$%&'*+/=?^_`{\|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$` | isValid | `whatwg-html-email`, "valid e-mail address" | consensus | read |
| `email.R4` | Cada rótulo do domínio tem de 1 a 63 caracteres: letras, dígitos e hífens ASCII, sem começar nem terminar com hífen | isValid | `whatwg-html-email` (gramática; 63 pela RFC 1034 seção 3.5, como citada lá) | consensus | read |
| `email.R5` | O domínio pode ser um rótulo só (`a@b`, `user@localhost`) ou só dígitos (`user@192.168.0.1`). Não há checagem do domínio de topo | isValid | `whatwg-html-email` (sem regra de TLD) | consensus | read |
| `email.R6` | Pontos são permitidos em qualquer lugar da parte local: no início, no fim ou repetidos (`.a@example.com`, `a..b@example.com`). Segue a gramática do WHATWG `1*( atext / "." )`. A RFC 5322 proíbe (Ponto em aberto 2) | isValid | `whatwg-html-email` (gramática) | consensus | read |
| `email.R7` | Caixa não é significativa. Nada vira minúsculo, e `USER@EXAMPLE.COM` é válido | isValid | `whatwg-html-email` (a expressão aceita as duas caixas); C-NORM-5 (a fonte não tem regra de caixa) | convention | n/a |
| `email.R8` | Só caracteres ASCII são aceitos. Letras não ASCII na parte local ou no domínio tornam o valor inválido. Rótulos punycode (`xn--...`) passam, por serem ASCII. A prosa do WHATWG diz que o conjunto de caracteres é Unicode, mas a expressão regular é só ASCII. Seguimos a expressão (Ponto em aberto 3) | isValid | `whatwg-html-email` (expressão regular) | consensus | read |
| `email.R9` | Sem parte local entre aspas, sem endereço IP entre colchetes, sem espaços, sem segundo `@`. A gramática e a expressão impõem isso | isValid | `whatwg-html-email` | consensus | read |
| `email.R10` | `email.isValid` não recebe opções e não tem `mode` | isValid | D9 (sem regra do governo); D18 não lista modo para e-mail | convention | n/a |
| `email.R11` | Valor que não é texto, ou vazio, é `false` | isValid | C-SIG-1 | convention | n/a |
| `email.R12` | A checagem é só de sintaxe. Não consulta DNS, registros MX nem caixas postais | isValid | D9 | convention | n/a |

Algoritmo (R1-R9, nesta ordem): aparar (R1); se tiver mais de 256 caracteres, falso (R2); se o valor não tiver exatamente um `@`, falso (R9); conferir a parte local contra o conjunto de `atext` e pontos (R3, R6); conferir cada rótulo do domínio (R4, R5, R8); verdadeiro se todas as checagens passarem; senão, falso.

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
- Valor com mais de 256 caracteres: `false` (R2).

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

Todos os resultados derivados foram conferidos com uma execução em Python da expressão da R3 sobre 33 valores (nenhum divergiu). O script é `/tmp/p2build/email_check.py` (fora do repositório).

## Pontos em aberto

1. **Expressão regular a conferir.** A expressão da R3 veio de uma busca que resume a página. Antes do freeze, comparar caractere por caractere com a página da especificação WHATWG. Também atualizar o `sources.json` (`whatwg-html-email` com status `read`, data 20/12/2026). Pietro: confirmar o WHATWG como regra do produto (D9).
2. **Pontos na parte local (R6).** O WHATWG aceita `.a`, `a.` e `a..b`. A RFC 5322 não. Pietro: manter o WHATWG (como diz a D9), ou rejeitar pontos no início, no fim e repetidos. Manter significa que o `isValid` aceita alguns endereços que servidores de e-mail recusam.
3. **Unicode e IDN (R8).** A prosa do WHATWG diz que o conjunto de caracteres é Unicode, mas a expressão é ASCII. Comportamento atual: só ASCII. Opções: manter; aceitar domínios IDN como punycode `xn--` (já é assim); aceitar partes locais não ASCII (SMTPUTF8). Nenhuma delas tem fonte além da expressão. Pietro: decidir.
4. **Limites de tamanho.** Não aplicados: o 64 (parte local) e o 254 (endereço) da RFC 5321. Não lemos a RFC 5321. Os únicos limites são o rótulo de 63 (R4) e o teto de 256 (R2, C-NORM-8). Pietro: manter, ou acrescentar 64 e 254 depois de ler a RFC 5321.
5. **Trim (R1).** Convenção pela C-NORM-2. Confirmar.
6. **Contraste com a chave de e-mail Pix (fora desta função).** A deep research da Fase 1 (`deep-research.txt` linha 468, Tier 2, citando o br-validators) dá a chave Pix de e-mail como minúscula, com máximo de 77 caracteres. É o domínio `pixKey`. O `email.isValid` não a aplica: não põe em minúsculas e não tem o teto de 77. O doc do `pixKey` precisa decidir.
7. **RFC 5322 do IETF.** Não usada, e não está em `sources.json`. Id proposto `ietf-rfc5322` (sources-4, linha 54), registrado como "não usada".
