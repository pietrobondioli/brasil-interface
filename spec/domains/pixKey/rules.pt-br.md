# Chave Pix (`pixKey`)

> Catálogo (gerado, não editar): família `payments` · `pixKey.getInfo` (consensus, read, ainda sem contrato), `pixKey.isValid` (consensus, read, ainda sem contrato)
>
> O texto em PT-BR é normativo (C-DOC-1). Este arquivo deve ter os mesmos ids de regra de `rules.en.md`.

## O que é

Chave Pix é o identificador que o DICT (o diretório nacional de chaves Pix, mantido pelo BCB) guarda para uma conta de pagamento. Uma chave é de um de cinco tipos: número de celular, e-mail, CPF, CNPJ ou chave aleatória (EVP, um UUID gerado pelo DICT). Este documento cobre só o formato da chave, para que `isValid` diga se uma chave está bem formada. Não confere se a chave está cadastrada no DICT nem se ela pertence a quem a informa (ponto em aberto 4).

## Fontes

| Id | Fonte | Tier | Localizador | Status | Notas |
|---|---|---|---|---|---|
| `bcb-manual-dict` | Manual Operacional do DICT v8.5 (IN BCB 766/2026) | 1 | Seção "Chaves Pix", tabela de formatos; nota 2 (chave aleatória) | read | Texto arquivado (`spec/evidence/bcb-manual-dict.txt`). Dá: celular em E.164 (`+XXXXXXXXXXXXX`); e-mail `xxxxxxxx@xxxxxxx.xxx(.xx)`, com no máximo 77 caracteres, validado por expressão regular da especificação da API do DICT (não arquivada); CPF com 11 números, sem pontos nem traços; CNPJ alfanumérico, 14 caracteres, sem pontos nem traços; chave aleatória como UUID conforme a RFC 4122. As expressões regulares não estão no texto do manual que lemos. |
| `bcb-manual-iniciacao-pix` | Manual de Padrões para Iniciação do Pix v2.11.0 | 1 | - | read | Lido. Nenhuma regra aqui o cita. O manual do DICT acima é a fonte dos formatos de chave. |
| `dr-a15` | Compilação secundária de pesquisa (dez. 2026), A15 Pix | 2 | Seção A15 | read | Dá as expressões regulares do celular (`^\+55[1-9]{2}9\d{8}$`), do CNPJ (`^[0-9A-Z]{12}\d{2}$`) e da chave aleatória (`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`), e a regra de 77 caracteres do e-mail. As expressões são da própria compilação; o texto da API do DICT de onde vêm não foi lido. Verificada por consistência interna, não como autoridade. |

O que as fontes **não** resolvem: a expressão regular do e-mail (R3, ponto em aberto 1), a caixa e os bits de versão da chave aleatória (ponto em aberto 2) e se a chave está cadastrada (ponto em aberto 4).

Regras de outros domínios usadas: as regras de CPF de `cpf` (R1-R5) e os dígitos verificadores do CNPJ de `cnpj` (R5, R6). O DDD do celular é conferido com os 67 códigos de `areaCode` (R1).

## Funções

| Spec id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `pixKey.isValid` | predicado | `(value: string) -> bool` | nenhuma | nenhum (devolve `false`) |
| `pixKey.getInfo` | inspect | `(value: string) -> record<PixKeyInfo>`, onde `PixKeyInfo = { type: string }` (`"phone"`, `"email"`, `"cpf"`, `"cnpj"` ou `"random"`; os nomes são nossos) | nenhuma | `invalid_input` (o valor não é chave válida, R8) |

## Normalização

- Só remover espaços das bordas (C-NORM-2). Nenhum outro caractere é removido ou trocado: o DICT guarda as chaves sem separadores (R4, R5), e a regra de caixa de R5 e R6 é exata.
- Alfabeto: depende do tipo (R2-R6). Só ASCII.

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localizador) | Proveniência | Status |
|---|---|---|---|---|---|
| `pixKey.R1` | A chave é primeiro aparada (C-NORM-2). Depois precisa casar com o formato de exatamente um tipo (R2-R6). O tipo sai da forma: `+` no início é celular; `@` é e-mail; 11 dígitos são CPF; 14 caracteres `0-9` e `A-Z` são CNPJ; 36 caracteres com hífens nas posições 9, 14, 19 e 24 são chave aleatória. Qualquer outro valor é inválido | todas | `bcb-manual-dict` (tabela de chaves: um formato por tipo); C-NORM-2 | official | read |
| `pixKey.R2` | Celular: `+55`, um DDD, depois `9` e 8 dígitos: `^\+55[1-9]{2}9\d{8}$`. O DDD tem de ser um dos 67 códigos de `areaCode` (R1), o modo estrito do DEC-65 | isValid, getInfo | `bcb-manual-dict` (E.164, `+XXXXXXXXXXXXX`); `dr-a15` (expressão regular); `areaCode` R1 (lista de DDD) | consensus | read |
| `pixKey.R3` | E-mail: no máximo 77 caracteres no total, no formato `xxxxxxxx@xxxxxxx.xxx(.xx)` do manual do DICT. A expressão regular da API do DICT é o ponto em aberto 1 | isValid, getInfo | `bcb-manual-dict` (linha do e-mail: o formato e o máximo de 77) | official | read |
| `pixKey.R4` | CPF: exatamente 11 dígitos, sem pontos nem traços. Os dígitos têm de passar nas regras de CPF de `cpf` (R3 a R5: dígitos verificadores e valor sem todos os dígitos iguais) | isValid, getInfo | `bcb-manual-dict` (CPF, 11 dígitos, sem separadores); `dr-a15` (`^\d{11}$` e DV válido); `cpf` R3-R5 | consensus | read |
| `pixKey.R5` | CNPJ: exatamente 14 caracteres de `0`-`9` e `A`-`Z`, sem pontos, barras ou traços. Letra minúscula não é aceita. Os dígitos verificadores têm de passar nas regras de `cnpj` (R5, R6, com o valor ASCII menos 48 de R4) | isValid, getInfo | `bcb-manual-dict` (CNPJ, 14 caracteres alfanuméricos, sem separadores); `dr-a15` (`^[0-9A-Z]{12}\d{2}$`); `cnpj` R4-R6; C-NORM-5 (caixa) | consensus | read |
| `pixKey.R6` | Chave aleatória: 36 caracteres na forma `8-4-4-4-12` hexadecimal, minúscula (`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`). Os bits de versão e de variante não são conferidos (ponto em aberto 2) | isValid, getInfo | `bcb-manual-dict` (UUID conforme a RFC 4122); `dr-a15` (expressão regular) | consensus | read |
| `pixKey.R7` | `isValid` devolve `true` se, e só se, o valor passa em R1 e na regra do seu tipo (R2-R6; para e-mail, R3 e R9). Nunca levanta erro por causa do valor (C-SIG-1). Não confere o cadastro no DICT (ponto em aberto 4) | isValid | C-SIG-1; R1-R6, R9; DEC-60 (hold parcial: a regra de validade do DICT) | convention | - |
| `pixKey.R8` | `getInfo` devolve `{ type }` para um valor que `isValid` aceita. Para qualquer outro valor levanta `invalid_input` (C-SIG-6) | getInfo | C-SIG-6; C-ERR-1 | convention | - |
| `pixKey.R9` | E-mail: exatamente um `@`, com pelo menos um caractere de cada lado. Leitura nossa do formato, que o manual não imprime | isValid, getInfo | R3; C-PROV-1 (convention) | convention | - |

## Casos de borda

- `""` e `"   "`: `isValid` dá `false`; `getInfo` levanta `invalid_input` (R1). Convenção.
- `"+5511987654321"` (celular, DDD 11, `9` e 8 dígitos): válido (R2). `"+5511 98765-4321"` (com separadores): inválido (R2). Nenhum separador é removido.
- `"+5510998765432"` (DDD 10): inválido (R2, DDD fora dos 67 códigos). É o vetor de teste do `dr-a15`, que usa um DDD que não existe.
- `"pix@bcb.gov.br"`: válido (R3). `"Pix@bcb.gov.br"`: passa em R3 como está escrito; se maiúscula é aceita, é o ponto em aberto 1.
- `"52998224725"` (CPF com DV válido): válido (R4). `"529.982.247-25"`: inválido (R4, sem separadores).
- `"11111111111"` (11 dígitos iguais): inválido (R4, regra de CPF R5).
- `"12ABC34501DE35"` (CNPJ com letras, DV válido): válido (R5). `"12abc34501de35"` (minúsculas): inválido (R5). `"12.ABC.345/01DE-35"`: inválido (R5).
- `"123e4567-e89b-12d3-a456-426655440000"` (UUID minúsculo): válido (R6). `"123E4567-E89B-12D3-A456-426655440000"` (maiúsculas): inválido (R6). Ponto em aberto 2.
- Valor com mais de 256 caracteres: `isValid` dá `false` (C-NORM-8).
- Um valor que caberia em dois tipos: `+a@b.co` tem `+` no início e `@`. R1 lê o `+` primeiro, então é celular e falha em R2 (inválido). Nenhum outro par de formatos se sobrepõe: CPF, CNPJ e chave aleatória não têm `+` nem `@`, e os tamanhos são diferentes.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `+5511987654321` | isValid | true | R1, R2, R7 | derived | DDD 11 está nos 67 códigos |
| `+5510998765432` | isValid | false | R2, R7 | secondary | vetor de `dr-a15`; o DDD 10 não existe |
| `pix@bcb.gov.br` | isValid | true | R1, R3, R7 | secondary | exemplo de `dr-a15` |
| `123e4567-e89b-12d3-a456-426655440000` | isValid | true | R1, R6, R7 | secondary | exemplo de `dr-a15` |
| `52998224725` | isValid | true | R1, R4, R7 | derived | exemplo de `cpf`, DV válido |
| `11111111111` | isValid | false | R4 | derived | dígitos todos iguais (`cpf` R5) |
| `12ABC34501DE35` | isValid | true | R1, R5, R7 | secondary | exemplo de `cnpj` com DV alfanumérico válido |
| `12ABC34501DE36` | isValid | false | R5 | derived | DV errado |
| `52998224725` | getInfo | `{ type: "cpf" }` | R1, R4, R8 | derived | tipo pela forma |
| `pix@` | getInfo | erro `invalid_input` | R3, R8 | derived | sem domínio depois do `@` |

## Pontos em aberto

1. **Expressão regular do e-mail.** O manual do DICT diz que o e-mail é validado pela expressão regular da especificação da API do DICT. Essa especificação não foi lida, então R3 confere só o `@`, o tamanho e as partes não vazias. Em aberto: ler a especificação da API do DICT, ou aceitar R3 como está. A caixa também não está decidida.
2. **Chave aleatória: caixa e bits de versão.** O manual diz UUID conforme a RFC 4122. O `dr-a15` dá uma expressão regular em minúsculas sem conferir o nibble de versão. Em aberto: a chave é guardada em minúsculas, e os bits de versão e de variante têm de ser conferidos?
3. **Expressão regular do celular.** O `dr-a15` dá `9` depois do DDD, que é a forma de celular. O manual diz E.164, e a lista de DDD segue `areaCode`. Em aberto: confirmar a regra do `9` com o texto da API do DICT.
4. **Cadastro e titularidade não conferidos.** A regra do DICT sobre a validade da chave (cadastro, situação, titular) está em hold parcial (DEC-60). `isValid` confere só o formato. Uma chave que passa não está, por isso, cadastrada.
5. **DDD estrito (DEC-65).** O DDD do celular é conferido com os 67 códigos, como em `phone`. Esta é a leitura estrita. A leitura permissiva (qualquer `[1-9]{2}`) não é usada.
6. **Nome do campo de `getInfo`.** `type` e os valores são nomes desta biblioteca. As fontes dão os tipos só por extenso.
