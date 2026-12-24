# Inscrição SUFRAMA (`suframa`)

> Catálogo (gerado, não editar): família `check-digit-documents` · `suframa.format` (consensus, read), `suframa.generate` (consensus, read), `suframa.isValid` (consensus, read), `suframa.parse` (consensus, read)
>
> O texto em PT-BR é normativo (C-DOC-1). Este arquivo deve ter os mesmos ids de regra de `rules.en.md`.

## O que é

A Inscrição SUFRAMA identifica a empresa que recebe os benefícios fiscais da Zona Franca de Manaus. É um campo numérico de 9 posições, `AANNNNNND`, em que o último dígito é o dígito verificador. Um valor de 8 dígitos recebe um `0` à esquerda até ficar com 9. O valor não pode começar com `00`. O dígito verificador é módulo 11 com pesos próprios (R5).

## Fontes

| Id | Fonte | Tier | Localizador | Status | Notas |
|---|---|---|---|---|---|
| `dr-a12` | Compilação secundária de pesquisa (dez. 2026), A12 SUFRAMA e registros profissionais | 2 | Seção A12 | read | Dá o campo (8 ou 9 posições, zeros à esquerda, prefixo `00` vedado), os pesos [9, 8, 7, 6, 5, 4, 3, 2], a regra do resto e três exemplos trabalhados. Diz que os leiautes são Tier 1, mas cita só pela NT 2026.002. Verificada por consistência interna, não como autoridade. |
| `nfe-nt-2026-002` | NT 2026.002 da NF-e (Reforma Tributária; campo SUFRAMA) | 1 | Não encontrada | unconfirmed | Pesquisada. Não foi achada nota técnica 2026.002 da NF-e sobre SUFRAMA (`spec/evidence/index.json`, motivo registrado). O `dr-a12` a cita para a `Rejeição 1186` (DV inválido) e para os arts. 451 e 466 da LC 214/2025. Nenhuma regra aqui depende dela. |

O que as fontes **não** resolvem: se a regra vem de algum ato da SUFRAMA ou da Receita (nenhum ato foi lido), o que os leiautes dizem sobre o campo (a NT não foi achada) e se um valor de 8 dígitos é aceito como entrada ou só como dado guardado.

Citações erradas, não readicionar: `NT 2026.002` como fonte do campo SUFRAMA. O texto que procuramos não está na evidência.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `suframa.isValid` | predicado | `(value: string) -> bool` | nenhuma | nenhum (devolve `false`) |
| `suframa.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `suframa.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `suframa.generate` | generate | `() -> string` | nenhuma | nenhum |

`format` e `parse` devolvem o mesmo valor, porque as fontes não dão máscara (ponto em aberto 3).

## Normalização

- Só remover espaços das bordas (C-NORM-2). Nenhum separador é aceito: as fontes não dão nenhum (C-NORM-3 não se aplica).
- Alfabeto: só dígitos ASCII `0`-`9` (C-NORM-4).
- Tamanho: 8 ou 9 caracteres depois do trim (R1). Nenhum outro (C-NORM-7).
- Forma canônica: 9 dígitos (R3), por exemplo `012345678`.
- Máscara de exibição: nenhuma nas fontes.

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localizador) | Proveniência | Status |
|---|---|---|---|---|---|
| `suframa.R1` | Depois do trim, o valor tem 8 ou 9 dígitos ASCII. Outro tamanho, ou uma letra ASCII, torna o valor inválido; qualquer outro caractere é um símbolo (R2) | todas | `dr-a12` (A12: "8 ou 9 posições") | consensus | read |
| `suframa.R2` | Não há separadores. Ponto, hífen, espaço ou qualquer outro símbolo dentro do valor tornam o valor inválido | todas | C-NORM-3; `dr-a12` (o campo não tem separador) | convention | - |
| `suframa.R3` | Forma canônica: 9 dígitos. Valor de 8 dígitos recebe um `0` à esquerda (`12345678` vira `012345678`) | format, parse, isValid, generate | `dr-a12` (A12: "preenchidos com 0 à esquerda") | consensus | read |
| `suframa.R4` | A forma canônica não começa com `00`. Esse valor é inválido, mesmo que R5 valha | isValid, format, parse, generate | `dr-a12` (A12: "vedado o prefixo 00") | consensus | read |
| `suframa.R5` | Dígito verificador DV (posição 9): pesos 9, 8, 7, 6, 5, 4, 3, 2 nos 8 primeiros dígitos; s = soma de dígito × peso; r = s mod 11; DV = 0 se r < 2, senão 11 − r. Mapa completo: r = 0 → 0, 1 → 0, 2 → 9, 3 → 8, 4 → 7, 5 → 6, 6 → 5, 7 → 4, 8 → 3, 9 → 2, 10 → 1 | isValid, generate | `dr-a12` (A12: pesos, `dv = 0 se r < 2, ou 11 - r`); três exemplos trabalhados lá | consensus | read |
| `suframa.R6` | `isValid` é `true` se, e só se, valem R1, R3, R4 e R5. Nunca levanta erro por causa do valor (C-SIG-1) | isValid | C-SIG-1; R1-R5 | convention | - |
| `suframa.R7` | `format` e `parse` devolvem a forma canônica (R3) de um valor que cumpre R1, R2 e R4. Não conferem R5 (C-SIG-2). Qualquer outro valor levanta `invalid_input` | format, parse | C-SIG-2; C-SIG-4 | convention | - |
| `suframa.R8` | `generate` sorteia uniformemente os 8 primeiros dígitos, com os dois primeiros não ambos `0`, e depois calcula o DV (R5). O resultado está na forma canônica e `isValid` dá `true` para ele. É só dado de teste (C-SIG-5) | generate | `dr-a12` (R4, R5); C-SIG-5 | convention | - |

Exemplo trabalhado (R5), `200123459`: dígitos 2 0 0 1 2 3 4 5, pesos 9 8 7 6 5 4 3 2. s = 18 + 0 + 0 + 6 + 10 + 12 + 12 + 10 = 68. r = 68 mod 11 = 2. DV = 11 − 2 = 9. A posição 9 é `9`: confere.

## Casos de borda

- `""` e `"   "`: `isValid` dá `false`; `format` e `parse` levantam `invalid_input` (R1, C-SIG-1). Convenção.
- `"12345678"` (8 dígitos): forma válida. Canônica `012345678`. O DV dela é 8, mas R5 dá 9: `isValid` é `false`. A forma de entrada de 8 dígitos é decidida em DEC-291.
- `"200123459"`: válido (R5). `"200123450"`: DV 0 não é 9: inválido (R5).
- `"001234560"` (prefixo `00`): inválido em isValid, format e parse (R4), mesmo com o DV certo.
- `"1234567890"` (10 dígitos) e `"12345678A"`: inválidos (R1). Sem preenchimento além de 9 (C-NORM-7).
- `"20.012.345-9"`: inválido (R2). Nenhum separador é removido.
- Valor com mais de 256 caracteres: `isValid` dá `false` (C-NORM-8).
- Dígitos de largura total: inválidos (C-NORM-4).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `200123459` | isValid | true | R1, R5, R6 | secondary | `dr-a12`, exemplo 1 (`s=68, r=2 → 9`) |
| `010234560` | isValid | true | R5, R6 | secondary | `dr-a12`, exemplo 2 (`s=78, r=1 → 0`) |
| `600100235` | isValid | true | R5, R6 | secondary | `dr-a12`, exemplo 3 (`s=72, r=6 → 5`) |
| `200123450` | isValid | false | R5 | derived | DV é 9, não 0 |
| `12345678` | format | `012345678` | R3, R7 | derived | preenchimento à esquerda |
| `12345678` | isValid | false | R3, R5 | derived | DV esperado 9, valor tem 8 |
| `001234560` | isValid | false | R4 | derived | prefixo `00` |
| `001234560` | format | erro `invalid_input` | R4, R7 | convention | prefixo `00` |
| `001234560` | parse | erro `invalid_input` | R4, R7 | convention | prefixo `00` |
| `1234567890` | format | erro `invalid_input` | R1, R7 | convention | tamanho 10 |
| `generate()` | generate | 9 dígitos, `isValid` true, sem prefixo `00` | R3, R4, R5, R8 | model | propriedade (oráculo) |

## Pontos em aberto

1. **Nenhum ato Tier 1 lido.** As regras se apoiam na compilação `dr-a12` (Tier 2, consenso). Para passar a `official`, é preciso ler e arquivar o texto da SUFRAMA ou da Receita que fixa o campo. Até lá a proveniência é `consensus` (DEC-60, DEC-147).
2. **NT 2026.002 não achada.** `nfe-nt-2026-002` está `missing` em `spec/evidence/index.json`. A nota da NF-e que o `dr-a12` cita para o campo e para a `Rejeição 1186` não foi localizada. Em aberto: o id correto da nota, se existir.
3. **Resolvido (DEC-290): `format` e `parse` são iguais.** As fontes não dão máscara, então as duas devolvem a forma canônica. Mantidas as duas, como no catálogo.
4. **Resolvido (DEC-291): entrada de 8 dígitos (R3).** O campo tem 9 posições, e valores de 8 são preenchidos com `0` à esquerda. `isValid`, `format` e `parse` aceitam os 8 dígitos. A fonte fala de dados guardados, não de entrada: é uma escolha, não uma leitura de Tier 1.
