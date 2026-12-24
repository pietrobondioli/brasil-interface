# BR Code do Pix (`pixCode`)

> Catálogo (gerado, não editar): família `payments` · `pixCode.build` (official, read), `pixCode.getInfo` (consensus, read), `pixCode.isValid` (consensus, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O BR Code é o texto (payload) dentro de um QR Code de pagamento Pix, no padrão EMV para QR Codes de pagamento (modo apresentado pelo recebedor, MPM). O recebedor gera o código e o pagador lê e paga.

O payload é uma lista de campos: ID de 2 dígitos, tamanho de 2 dígitos e valor. Os templates 26 a 51 guardam os arranjos (o Pix é o GUI `br.gov.bcb.pix`). O último campo é o CRC-16 (ID 63).

Este domínio lê o código estático (chave) e o dinâmico (URL). Gera o código estático. Não lê o payload JSON da URL nem o código composto (recorrência).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `bcb-manual-brcode` | Manual BR Code: QR Codes para iniciação de pagamentos no SPB, versão 2.0.1 (BCB) | 1 | p. 3 (histórico), p. 8 a 13 (tabela 1 na p. 10; exemplo nas p. 12 e 13) | read | Texto em `spec/evidence/bcb-manual-brcode.txt`. Não define conjunto de caracteres (a v2.0.0 tirou só a regra alfanumérica, p. 3). Não diz que o CRC é o último campo. Dá o polinômio e o valor inicial do CRC, não a reflexão nem o XOR final. |
| `bcb-manual-iniciacao-pix` | Manual de Padrões para Iniciação do Pix, versão 2.11.0 (BCB) | 1 | p. 8 a 15 (campos, GUI, URL, txid), p. 21 (txid da API), p. 28 a 29 (dinâmico), p. 35 (composto), p. 51 | read | Texto em `spec/evidence/bcb-manual-iniciacao-pix.txt`. Traz os limites de cada campo Pix. Não define o formato da chave (é `pixKey`). O `dr-a15` cita a v2.10.0: usamos o texto lido (2.11.0). |
| `dr-a15` | Compilação de pesquisa A15, Pix (chaves DICT e payload BR Code) | 2 | A15, último parágrafo | read | Única fonte de "o CRC é o último campo". Traz três CRCs de exemplo (CPF, CNPJ alfanumérico, EVP) sem o payload completo: não viram caso. |

Os CRCs impressos nos manuais (BR Code p. 12-13; Pix p. 13-14, p. 28-29 e p. 35) foram conferidos com um cálculo separado: todos batem. Nenhuma fonte citada tem erro conhecido de citação.

## Funções

| Id da spec | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `pixCode.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (devolve `false`) |
| `pixCode.getInfo` | inspect | `(value: string) -> record<PixCodeInfo>`, com `PixCodeInfo = { pixKey: optional<string>, url: optional<string>, description: optional<string>, amount: optional<decimal>, txid: string, merchantName: string, merchantCity: string }` | nenhuma | `invalid_input`, `invalid_check_digit` |
| `pixCode.build` | build | `(fields: record<PixCodeInput>) -> string`, com `PixCodeInput = { pixKey: string, merchantName: string, merchantCity: string, amount: optional<decimal>, txid: optional<string>, description: optional<string> }` | nenhuma (ponto em aberto 3) | `invalid_argument` |

## Normalização

- C-NORM-1 vale: o valor é string. C-NORM-2 vale: tira espaços das pontas.
- Separadores: nenhum. C-NORM-3 não se aplica, porque o payload é uma sequência de campos marcados, não um identificador, e o C-NORM-3 vale só para identificadores. Caixa: nenhuma troca (C-NORM-5 não se aplica); o payload é o que foi lido. A única comparação sem diferença de caixa é o GUI (R11).
- Limite: 512 caracteres (R1). É maior que o limite de 256 do C-NORM-8, porque o exemplo do manual tem 270 (ponto em aberto 2).
- Alfabeto: ASCII imprimível (R2). Nada é convertido: os campos são texto.
- Forma canônica: o próprio payload depois do corte. `build` devolve essa forma.

## Regras

| Regra | Afirmação | Aplica a | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `pixCode.R1` | O valor é uma string. Depois de tirar espaços das pontas (C-NORM-2), tem no máximo 512 caracteres. Valor que não é string: `isValid` dá `false`; `getInfo` gera `invalid_input`. O limite de 512 substitui o de 256 do C-NORM-8, porque o exemplo do manual tem 270 caracteres (ponto em aberto 2). | isValid, getInfo | `bcb-manual-brcode`, p. 13, 270-character example | convention | n/a |
| `pixCode.R2` | Depois do corte, cada caractere é ASCII imprimível (U+0020 a U+007E). Acento ou outro caractere torna o valor inválido. Os manuais não definem o conjunto de caracteres (ponto em aberto 1). | isValid, getInfo, build | manuais silenciam (ponto em aberto 1) | convention | n/a |
| `pixCode.R3` | Um campo tem ID de 2 dígitos (`00` a `99`), tamanho de 2 dígitos e valor com exatamente esse número de caracteres. Os campos vêm um após o outro, sem espaço. Tamanho que passa do fim, ou ID e tamanho que não são dígitos, torna o valor inválido. | isValid, getInfo, build | `bcb-manual-brcode`, p. 8 (TLV form), p. 9 (length counts characters) | official | read |
| `pixCode.R4` | Os templates 26 a 51 (arranjos) e 62 (dados adicionais) são formados por campos no formato do R3. | isValid, getInfo, build | `bcb-manual-brcode`, p. 9 (templates 26-51), p. 10 (template 62) | official | read |
| `pixCode.R5` | Cada ID aparece uma vez no nível raiz. ID repetido na raiz torna o valor inválido. | isValid, getInfo, build | `bcb-manual-brcode`, p. 9 (no duplicate root IDs) | official | read |
| `pixCode.R6` | O campo 00 (versão do payload) tem valor `01`. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10, table row 00 | official | read |
| `pixCode.R7` | Estão presentes os campos raiz 00, 52, 53, 58, 59, 60, 62 e 63, e o template 62 tem o campo 05. | isValid, getInfo | `bcb-manual-brcode`, p. 10, table (M marks), row 05 inside 62 | official | read |
| `pixCode.R8` | O campo 63 é o último. O payload termina em `6304` seguido de 4 caracteres. Qualquer texto depois torna o valor inválido. | isValid, getInfo | `dr-a15`, A15, last paragraph (the CRC ends the payload) | consensus | read |
| `pixCode.R9` | O campo 63 tem tamanho `04`. Seu valor é o CRC-16/CCITT-FALSE (polinômio `0x1021`, valor inicial `0xFFFF`, sem reflexão, XOR final `0x0000`) de todo o payload até e inclusive `6304`, em 4 dígitos hexadecimais. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10, row 63 and note 10; p. 12-13 (example CRC AD38); `bcb-manual-iniciacao-pix`, p. 13-14 (CRC 1D3D), p. 28-29 (CRC 64E4) | official | read |
| `pixCode.R10` | Os 4 dígitos do CRC são maiúsculos (`AD38`). CRC em minúsculo (`ad38`) torna o valor inválido com `invalid_input`, porque é erro de formato. | isValid, getInfo | exemplos do manual (maiúsculas) | convention | n/a |
| `pixCode.R11` | Todo template de 26 a 51 tem o campo 00 (GUI). Deve haver um template Pix: o template cujo GUI é `br.gov.bcb.pix`, sem diferença de maiúsculas. Sem ele, o valor é inválido. | isValid, getInfo, build | `bcb-manual-brcode`, p. 9 (at least one template; GUI is enough); `bcb-manual-iniciacao-pix`, p. 8 (GUI br.gov.bcb.pix, note 10: case insensitive) | official | read |
| `pixCode.R12` | Só pode haver um template Pix. Dois templates Pix tornam o valor inválido. O manual não diz isso (ponto em aberto 8). | isValid, getInfo | manuais silenciam (ponto em aberto 8) | convention | n/a |
| `pixCode.R13` | O template Pix tem a chave (01), a URL (25), ou os dois. Sem chave e sem URL, o valor é inválido. | isValid, getInfo | `bcb-manual-iniciacao-pix`, p. 11 (static: key M), p. 15 (dynamic: URL M) | official | read |
| `pixCode.R14` | A chave (01) tem de 1 a 77 caracteres. O formato da chave fica com `pixKey` (ainda sem doc). | isValid, getInfo, build | `bcb-manual-iniciacao-pix`, p. 11 (row 01, 01..77; note 22) | official | read |
| `pixCode.R15` | A informação adicional (02) tem de 1 a 72 caracteres. | isValid, getInfo, build | `bcb-manual-iniciacao-pix`, p. 11 (row 02, 01..72; note 24 on p. 11) | official | read |
| `pixCode.R16` | O template Pix tem no máximo 99 caracteres: 18 do GUI, mais 4 + tamanho da chave, mais 4 + tamanho da informação. Com chave e informação, a soma dos seus tamanhos é no máximo 73. Só com a chave, ela tem no máximo 77. | isValid, getInfo, build | `bcb-manual-iniciacao-pix`, p. 11 (notes 22 and 24), p. 12 (arithmetic) | official | read |
| `pixCode.R17` | A URL (25) tem de 1 a 77 caracteres e não tem prefixo de protocolo: nenhum `esquema://` no começo, seja qual for o esquema (`https://`, `ftp://`), em maiúsculas ou minúsculas. | isValid, getInfo | `bcb-manual-iniciacao-pix`, p. 10 (no protocol prefix; 77 characters), p. 15 (row 25) | official | read |
| `pixCode.R18` | O txid (62-05) tem de 1 a 25 caracteres. O template 62 tem no máximo 29 caracteres e sempre tem o campo 05. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10 (05 Reference Label 01..25; 62 05..29); `bcb-manual-iniciacao-pix`, p. 12 (25 characters) | official | read |
| `pixCode.R19` | `***` no txid quer dizer que não há identificador de transação. Quem gera o código põe `***` quando não tem txid. | getInfo, build | `bcb-manual-iniciacao-pix`, p. 12, note 25 (EMV 4.8.1.2) | official | read |
| `pixCode.R20` | Ao gerar, o txid é `***` ou tem de 1 a 25 letras (A a Z, a a z) e dígitos (0 a 9). Nenhum outro caractere. | build | `bcb-manual-iniciacao-pix`, p. 12 (allowed characters for the txid) | official | read |
| `pixCode.R21` | O valor (54) é opcional. Quando existe, tem de 1 a 13 caracteres, com ponto como separador decimal e sem separador de milhar. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10, row 54 (examples "0", "1.00", "123.99") | official | read |
| `pixCode.R22` | O valor tem no máximo 2 casas decimais, não tem sinal e não tem zero à esquerda, exceto `0`. Os exemplos do manual têm até 2 casas. Vale para ler e para gerar. A parte inteira tem no máximo 10 dígitos. | isValid, getInfo, build | exemplos do manual (até 2 casas); `bcb-manual-iniciacao-pix`, p. 20 (pattern `\d{1,10}\.\d{2}`) | convention | n/a |
| `pixCode.R23` | Campos fixos: 52 tem 4 dígitos (`0000` quando não informado); 53 vale `986` (real); 58 vale `BR`. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10 (rows 52, 53, 58) | official | read |
| `pixCode.R24` | O nome do recebedor (59) tem de 1 a 25 caracteres. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10 (row 59) | official | read |
| `pixCode.R25` | A cidade (60) tem de 1 a 15 caracteres. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10 (row 60) | official | read |
| `pixCode.R26` | O CEP (61) é opcional e tem de 1 a 99 caracteres. `getInfo` não devolve esse campo. | isValid, getInfo | `bcb-manual-brcode`, p. 10 (row 61) | official | read |
| `pixCode.R27` | O campo 01 (ponto de iniciação) é opcional e tem 2 caracteres. `12` quer dizer que o código serve para um só pagamento. `getInfo` não devolve esse campo. | isValid, getInfo | `bcb-manual-brcode`, p. 10 (row 01) | official | read |
| `pixCode.R28` | Em código dinâmico (com URL), o pagador ignora o valor (54) e o txid (62-05), mesmo que venham preenchidos. `getInfo` devolve os dois como estão no payload. | getInfo | `bcb-manual-iniciacao-pix`, p. 15 (value and txid not to be filled in a dynamic code) | official | read |
| `pixCode.R29` | Campos que `pixCode` não lê (02 a 25 de cartão, 27 a 51 de outros arranjos, 26-03, 64 a 79 e 80 a 99) não são conferidos. Só valem o formato do R3 e a regra de ID único do R5. | isValid, getInfo | `bcb-manual-brcode`, p. 8-9 (IDs 02-25 for cards and other arrangements) | convention | n/a |
| `pixCode.R30` | `isValid` dá `false` em qualquer falha. `getInfo` confere primeiro o formato, que é tudo menos o CRC (R9), e gera `invalid_input` se falhar. Só gera `invalid_check_digit` quando o formato está certo e o CRC falha (C-SIG-6). | isValid, getInfo | C-SIG-1, C-SIG-6 | convention | n/a |
| `pixCode.R31` | Build gera o código estático: campo 00 `01`; campo 26 com GUI `br.gov.bcb.pix`, chave (01) e informação (02) quando há; 52 `0000`; 53 `986`; 54 quando há valor; 58 `BR`; 59 nome; 60 cidade; 62 com o campo 05 (txid); e 63 com o CRC. Não gera 01: o código estático pode ser pago mais de uma vez. | build | `bcb-manual-iniciacao-pix`, p. 11 (static table), p. 13-14 (example) | official | read |
| `pixCode.R32` | Build põe os campos em ordem crescente de ID, com o 63 por último, e escreve o GUI em minúsculas, como nos exemplos do manual. | build | exemplos do manual (ordem e GUI) | convention | n/a |
| `pixCode.R33` | Build confere a chave só em tamanho e caracteres: de 1 a 77, ASCII imprimível e sem espaço. O formato (CPF, CNPJ, telefone, e-mail, chave aleatória) fica com `pixKey` (ainda sem doc). | build | `bcb-manual-iniciacao-pix`, p. 9, section 2.5.1 (DICT key formats, no spaces) | convention | n/a |
| `pixCode.R34` | Build recusa com `invalid_argument` qualquer campo de tipo errado, qualquer campo obrigatório (chave, nome, cidade) ausente ou com `null`, qualquer campo fora da regra, e qualquer campo que `PixCodeInput` não tem (`ammount`). Se mais de um campo está errado, o erro nomeia o primeiro na ordem em que `PixCodeInput` os declara (`pixKey`, `merchantName`, `merchantCity`, `amount`, `txid`, `description`) e a sua regra, qualquer que seja a ordem das chaves (DEC-366). Não corta, não tira espaços e não troca o valor. | build | C-ERR-1 | convention | n/a |
| `pixCode.R35` | Dentro de um template, um ID repetido torna o valor inválido. O manual não diz isso (convenção). | isValid, getInfo | manuais silenciam | convention | n/a |

## Casos de borda

- `""` e `"   "`: `isValid` dá `false`; `getInfo` gera `invalid_input` (R1). Convenção.
- Payload com espaços nas pontas: aceito, porque o corte tira os espaços (C-NORM-2).
- Acento em qualquer campo (`São Paulo`): inválido (R2). Os manuais não dizem se é aceito; ponto em aberto 1.
- Nome com 25 caracteres: válido. Com 26: inválido na leitura (R24). Na geração, `invalid_argument`, sem corte (R34).
- Chave com 77 caracteres: cabe só sem informação adicional (R16). Chave com 78 não cabe em um template de 99 caracteres; na geração, `invalid_argument`.
- Informação adicional de 64 caracteres com chave de 9: cabe, soma 73 (R16). Com 65: não cabe, `invalid_argument`.
- `***` no txid: válido e quer dizer sem txid (R19). txid vazio: inválido (R18). txid com 26 caracteres: inválido (R18).
- Valor `0`: válido (exemplo do manual). `0.00`: válido (até 2 casas). `1,00`, `01.00` e `123.456`: inválidos (R21, R22).
- Sem campo 54: `amount` vale `null`, que não é zero.
- GUI `BR.GOV.BCB.PIX`: válido (R11), como no exemplo de 270 caracteres do manual.
- URL com `https://`: inválida (R17). URL sem prefixo, com 77 caracteres: válida (R17).
- CRC em minúsculo (`1d3d`): `invalid_input`, porque é formato (R10). Não é `invalid_check_digit`.
- Payload com campo faltando e CRC errado: `invalid_input`, porque o formato vem antes do CRC (R30).
- Código só com cartão (campo 04) e sem template Pix: inválido (R11). Dois templates Pix: inválido (R12).
- Payload de 512 caracteres com campos 80 a 83 (que não são lidos): válido. Com 513: inválido (R1).
- Código composto (recorrência, com a URL de recorrência no template 80 a 99): fora do escopo. O template 26 do composto só de recorrência não tem chave nem URL, então é recusado (R13).

## Exemplos

Cada linha é um caso de `contract.json`, com o mesmo id. Os payloads de exemplo são gerados e conferidos por script (ver fontes).

| Caso | Entrada | Função | Resultado | Regras | Tipo de fonte | Fonte |
|---|---|---|---|---|---|---|
| `pixCode.isValid.0001` | Exemplo estático do manual | `isValid` | `true` | R3, R4, R5, R6, R7, R8, R9, R11, R13, R14, R18, R19, R23, R24, R25 | official | `bcb-manual-iniciacao-pix`, p. 13-14, 2.6.3 (static example) |
| `pixCode.isValid.0002` | Exemplo dinâmico do manual (URL, sem chave, ponto de iniciação 12) | `isValid` | `true` | R3, R8, R9, R11, R17, R19, R27, R28 | official | `bcb-manual-iniciacao-pix`, p. 28-29, 2.7.2 (dynamic example) |
| `pixCode.isValid.0003` | Exemplo de 270 caracteres com Pix, cartão e outro arranjo; txid com hífen | `isValid` | `true` | R1, R4, R18, R21, R26, R29 | official | `bcb-manual-brcode`, p. 12-13, 2.2 (270-character example) |
| `pixCode.isValid.0004` | CRC errado (última letra trocada) | `isValid` | `false` | R9 | derived | `pixCode.R9` |
| `pixCode.isValid.0005` | Tamanho do campo 59 diz 14 e o valor tem 13 (CRC refeito) | `isValid` | `false` | R3 | derived | `pixCode.R3` |
| `pixCode.isValid.0006` | Campo 59 (nome) ausente (CRC refeito) | `isValid` | `false` | R7 | derived | `pixCode.R7` |
| `pixCode.isValid.0007` | Payload cortado no meio | `isValid` | `false` | R3 | derived | `pixCode.R3` |
| `pixCode.isValid.0008` | Caractere depois do CRC | `isValid` | `false` | R8 | derived | `pixCode.R8` |
| `pixCode.isValid.0009` | GUI desconhecido no único template | `isValid` | `false` | R11 | derived | `pixCode.R11` |
| `pixCode.isValid.0010` | GUI em maiúsculas (a comparação ignora caixa) | `isValid` | `true` | R11 | derived | `pixCode.R11` |
| `pixCode.isValid.0011` | URL com prefixo https:// | `isValid` | `false` | R17 | derived | `pixCode.R17` |
| `pixCode.isValid.0012` | URL com 77 caracteres (máximo que cabe no template) | `isValid` | `true` | R17, R16 | derived | `pixCode.R17` |
| `pixCode.isValid.0013` | Chave com 77 caracteres (máximo) | `isValid` | `true` | R14, R16 | derived | `pixCode.R14` |
| `pixCode.isValid.0014` | Chave de 9 e informação de 64 (soma 73, o máximo) | `isValid` | `true` | R15, R16 | derived | `pixCode.R16` |
| `pixCode.isValid.0015` | String vazia | `isValid` | `false` | R1, R7 | convention | `pixCode.R1` |
| `pixCode.isValid.0016` | Só espaços | `isValid` | `false` | R1 | convention | `pixCode.R1` |
| `pixCode.isValid.0017` | Espaços nas pontas são tirados antes da leitura | `isValid` | `true` | R1 | convention | `C-NORM-2` |
| `pixCode.isValid.0018` | 513 caracteres: passa do limite (cap roda antes) | `isValid` | `false` | R1 | convention | `pixCode.R1` |
| `pixCode.isValid.0019` | 512 caracteres, com campos 80 a 83 que o pixCode não lê | `isValid` | `true` | R1, R29 | convention | `pixCode.R1` |
| `pixCode.isValid.0020` | Valor null (não é string) | `isValid` | `false` | R1 | convention | `C-NORM-1` |
| `pixCode.isValid.0021` | CRC em minúsculas | `isValid` | `false` | R10 | derived | `pixCode.R10` |
| `pixCode.isValid.0022` | Campo 59 repetido | `isValid` | `false` | R5 | derived | `pixCode.R5` |
| `pixCode.isValid.0023` | Versão do payload 02 | `isValid` | `false` | R6 | derived | `pixCode.R6` |
| `pixCode.isValid.0024` | Moeda 840 em vez de 986 | `isValid` | `false` | R23 | derived | `pixCode.R23` |
| `pixCode.isValid.0025` | Valor com vírgula | `isValid` | `false` | R21 | derived | `pixCode.R21` |
| `pixCode.isValid.0026` | Valor com 3 casas decimais | `isValid` | `false` | R22 | convention | `pixCode.R22` |
| `pixCode.isValid.0027` | Valor 0 (exemplo do manual) | `isValid` | `true` | R21 | derived | `pixCode.R21` |
| `pixCode.isValid.0028` | Valor 123.99 | `isValid` | `true` | R21, R22 | derived | `pixCode.R21` |
| `pixCode.isValid.0029` | Dois templates Pix (26 e 27) | `isValid` | `false` | R12 | derived | `pixCode.R12` |
| `pixCode.isValid.0030` | Só cartão (04), nenhum template Pix | `isValid` | `false` | R11 | derived | `pixCode.R11` |
| `pixCode.isValid.0031` | Template Pix só com informação, sem chave nem URL | `isValid` | `false` | R13 | derived | `pixCode.R13` |
| `pixCode.isValid.0032` | Com CEP (61) | `isValid` | `true` | R26 | derived | `pixCode.R26` |
| `pixCode.isValid.0033` | txid vazio | `isValid` | `false` | R18 | derived | `pixCode.R18` |
| `pixCode.isValid.0034` | txid de 26 caracteres (62 passa de 29) | `isValid` | `false` | R18 | derived | `pixCode.R18` |
| `pixCode.isValid.0035` | Campo 62 sem o 05 | `isValid` | `false` | R7 | derived | `pixCode.R7` |
| `pixCode.isValid.0036` | Dinâmico com valor e txid preenchidos (o pagador ignora) | `isValid` | `true` | R28 | derived | `pixCode.R28` |
| `pixCode.isValid.0037` | Campo 01 repetido dentro do template 26 | `isValid` | `false` | R35 | convention | `pixCode.R35` |
| `pixCode.isValid.0038` | URL com prefixo FTP:// (outro esquema, em maiúsculas) | `isValid` | `false` | R17 | derived | `pixCode.R17` |
| `pixCode.getInfo.0001` | Lê o estático do manual | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R3, R9, R11, R14, R19, R24, R25 | official | `bcb-manual-iniciacao-pix`, p. 13-14, 2.6.3 (static example) |
| `pixCode.getInfo.0002` | Lê o dinâmico do manual: sem chave, com URL | `getInfo` | `{url="pix.example.com/8b3da2f39a4140d1a91abd93113bd441", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R13, R17, R19, R27, R28 | official | `bcb-manual-iniciacao-pix`, p. 28-29, 2.7.2 (dynamic example) |
| `pixCode.getInfo.0003` | Lê o exemplo de 270 caracteres (valor 123.45, txid com hífen) | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", amount="123.45", txid="RP12345678-2019", merchantName="NOME DO RECEBEDOR", merchantCity="BRASILIA"}` | R18, R21, R24, R25, R29 | official | `bcb-manual-brcode`, p. 12-13, 2.2 (270-character example) |
| `pixCode.getInfo.0004` | Estático com informação adicional (02) | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", description="Mensalidade", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R15 | derived | `pixCode.R15` |
| `pixCode.getInfo.0005` | Com CEP: o CEP não é devolvido | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R26 | derived | `pixCode.R26` |
| `pixCode.getInfo.0006` | Valor "0" devolvido como texto | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", amount="0", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R21 | derived | `pixCode.R21` |
| `pixCode.getInfo.0007` | CRC errado: invalid_check_digit | `getInfo` | `invalid_check_digit` | R9, R30 | derived | `pixCode.R9` |
| `pixCode.getInfo.0008` | Tamanho errado no 59 (CRC certo) | `getInfo` | `invalid_input` | R3 | derived | `pixCode.R3` |
| `pixCode.getInfo.0009` | Campo 59 ausente | `getInfo` | `invalid_input` | R7 | derived | `pixCode.R7` |
| `pixCode.getInfo.0010` | CRC zerado: invalid_check_digit | `getInfo` | `invalid_check_digit` | R9 | derived | `pixCode.R9` |
| `pixCode.getInfo.0011` | Formato errado e CRC errado: invalid_input (formato primeiro) | `getInfo` | `invalid_input` | R30 | derived | `pixCode.R30` |
| `pixCode.getInfo.0012` | GUI desconhecido | `getInfo` | `invalid_input` | R11 | derived | `pixCode.R11` |
| `pixCode.getInfo.0013` | Só cartão, sem Pix | `getInfo` | `invalid_input` | R11 | derived | `pixCode.R11` |
| `pixCode.getInfo.0014` | Valor null | `getInfo` | `invalid_input` | R1 | convention | `C-NORM-1` |
| `pixCode.getInfo.0015` | CRC em minúsculas é formato errado | `getInfo` | `invalid_input` | R10 | derived | `pixCode.R10` |
| `pixCode.getInfo.0016` | Acento no nome (CRC refeito em UTF-8) | `getInfo` | `invalid_input` | R2 | convention | `pixCode.R2` |
| `pixCode.getInfo.0017` | Valor 10.00 | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", amount="10.00", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R21 | derived | `pixCode.R21` |
| `pixCode.getInfo.0018` | Dinâmico: valor e txid são devolvidos como estão no payload | `getInfo` | `{url="pix.example.com/8b3da2f39a4140d1a91abd93113bd441", amount="10.00", txid="ABC", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R28 | derived | `pixCode.R28` |
| `pixCode.getInfo.0019` | Chave de 77 caracteres | `getInfo` | `{pixKey="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R14 | derived | `pixCode.R14` |
| `pixCode.getInfo.0020` | ID 26 repetido | `getInfo` | `invalid_input` | R5 | derived | `pixCode.R5` |
| `pixCode.build.0001` | Gera o estático do manual, byte a byte | `build` | `00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-4266554400005204000053039865802BR5913Fulano de Tal6008BRASILIA62070503***63041D3D` | R31, R19, R14, R24, R25, R23, R3, R9, R11 | official | `bcb-manual-iniciacao-pix`, p. 13-14, 2.6.3 (static example) |
| `pixCode.build.0002` | Com valor 123.45 | `build` | payload de 147 caracteres, CRC `A5A2` | R21, R31 | derived | `pixCode.R31` |
| `pixCode.build.0003` | Com txid RP123 | `build` | payload de 139 caracteres, CRC `0988` | R20 | derived | `pixCode.R20` |
| `pixCode.build.0004` | Com informação adicional (02) | `build` | payload de 152 caracteres, CRC `EBE8` | R15, R31 | derived | `pixCode.R31` |
| `pixCode.build.0005` | Todos os campos opcionais, ordem dos IDs | `build` | payload de 162 caracteres, CRC `643B` | R32, R31 | derived | `pixCode.R32` |
| `pixCode.build.0006` | Chave de 9 e informação de 64 (soma 73, o máximo) | `build` | payload de 178 caracteres, CRC `701C` | R16, R33 | derived | `pixCode.R16` |
| `pixCode.build.0007` | Nome com 25 caracteres (máximo) | `build` | payload de 149 caracteres, CRC `1AB3` | R24 | derived | `pixCode.R24` |
| `pixCode.build.0008` | Cidade com 15 caracteres (máximo) | `build` | payload de 144 caracteres, CRC `5231` | R25 | derived | `pixCode.R25` |
| `pixCode.build.0009` | Valor 0 (exemplo do manual) | `build` | payload de 142 caracteres, CRC `9169` | R21 | derived | `pixCode.R21` |
| `pixCode.build.0010` | Chave de 77 caracteres (máximo) | `build` | payload de 178 caracteres, CRC `3FE8` | R14, R33 | derived | `pixCode.R14` |
| `pixCode.build.0011` | Nome com acento: recusado | `build` | `invalid_argument` | R2, R34 | convention | `pixCode.R2` |
| `pixCode.build.0012` | Nome com 26 caracteres: recusado, sem corte | `build` | `invalid_argument` | R24, R34 | convention | `pixCode.R24` |
| `pixCode.build.0013` | Nome vazio | `build` | `invalid_argument` | R24 | convention | `pixCode.R24` |
| `pixCode.build.0014` | Cidade com 16 caracteres | `build` | `invalid_argument` | R25 | convention | `pixCode.R25` |
| `pixCode.build.0015` | txid com hífen: recusado na geração | `build` | `invalid_argument` | R20 | convention | `pixCode.R20` |
| `pixCode.build.0016` | txid com 26 caracteres | `build` | `invalid_argument` | R18, R20 | convention | `pixCode.R20` |
| `pixCode.build.0017` | txid vazio (diferente de nulo, que vira ***) | `build` | `invalid_argument` | R20 | convention | `pixCode.R20` |
| `pixCode.build.0018` | Valor com vírgula | `build` | `invalid_argument` | R21 | convention | `pixCode.R21` |
| `pixCode.build.0019` | Valor negativo | `build` | `invalid_argument` | R21 | convention | `pixCode.R21` |
| `pixCode.build.0020` | Valor com 3 casas | `build` | `invalid_argument` | R22 | convention | `pixCode.R22` |
| `pixCode.build.0021` | Valor com zero à esquerda | `build` | `invalid_argument` | R22 | convention | `pixCode.R22` |
| `pixCode.build.0022` | Valor com 13 dígitos e sem ponto | `build` | `invalid_argument` | R21 | convention | `pixCode.R21` |
| `pixCode.build.0023` | Chave vazia | `build` | `invalid_argument` | R33 | convention | `pixCode.R33` |
| `pixCode.build.0024` | Chave com 78 caracteres | `build` | `invalid_argument` | R33, R14 | convention | `pixCode.R33` |
| `pixCode.build.0025` | Chave com espaço | `build` | `invalid_argument` | R33 | convention | `pixCode.R33` |
| `pixCode.build.0026` | Informação com 73 caracteres | `build` | `invalid_argument` | R15 | convention | `pixCode.R15` |
| `pixCode.build.0027` | Chave 9 + informação 65: 100 caracteres no template, passa de 99 | `build` | `invalid_argument` | R16 | convention | `pixCode.R16` |
| `pixCode.build.0028` | Chave numérica: tipo errado | `build` | `invalid_argument` | R34 | convention | `C-NORM-1` |
| `pixCode.build.0029` | Campo `ammount`, que `PixCodeInput` não tem | `build` | `invalid_argument` | R34 | convention | `C-OPT-1` |
| `pixCode.getInfo.0021` | Ida e volta 1: getInfo(build(x)) devolve x | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R31, R32 | derived | `pixCode.R31` |
| `pixCode.getInfo.0022` | Ida e volta 2: getInfo(build(x)) devolve x | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", description="Pagamento", amount="10.00", txid="ABC123", merchantName="NOME DO RECEBEDOR", merchantCity="BRASILIA"}` | R31, R32 | derived | `pixCode.R31` |
| `pixCode.getInfo.0023` | Ida e volta 3: getInfo(build(x)) devolve x | `getInfo` | `{pixKey="123456789", description="iiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiii", amount="0", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R31, R32 | derived | `pixCode.R31` |

## Pontos em aberto

1. **Conjunto de caracteres (R2).** Os manuais não dizem quais caracteres o campo aceita. A v2.0.0 tirou só a regra alfanumérica. Escolha desta versão: ASCII imprimível, porque o exemplo do manual é ASCII e todo leitor aceita. Alternativa: UTF-8, com tamanho em caracteres e CRC sobre os bytes UTF-8. Decisão: DEC-91.
2. **Limite de 512 (R1).** O C-NORM-8 diz 256. O exemplo do manual tem 270 caracteres (p. 13). Proposta: limite de 512 para este domínio. Decisão: DEC-91.
3. **Geração só estática.** Recomendado. O estático é o caso da loja (sem valor, sem txid, reutilizável). O dinâmico precisa de uma URL e de uma cobrança criada na API, que não está neste domínio. Decisão: DEC-91.
4. **Chave em `build` (R33).** `build` confere só tamanho e caracteres. O formato (CPF, CNPJ, telefone, e-mail, chave aleatória) é de `pixKey`, ainda sem doc. Decisão: DEC-91.
5. **txid (R18, R20).** `build` aceita só letras e dígitos, como manda o manual (p. 12). A leitura aceita qualquer caractere ASCII de 1 a 25, porque o exemplo de 270 caracteres (p. 12) tem hífen em `RP12345678-2019`. A v2.11.0 também diz 26 a 35 caracteres para o txid de cobrança da API (p. 21 e p. 51); não aplicamos isso aqui, porque é regra da API. Decisão: DEC-91.
6. **Dinâmico sem chave (R13).** A p. 7 (2.4.2) diz que o código dinâmico deve ter uma chave DICT. A tabela (p. 15) e o exemplo (p. 28) não têm chave. Seguimos a tabela e o exemplo: chave opcional quando há URL.
7. **Composto (IDs 80 a 99) fora do escopo.** O código composto tem recorrência. Os CRCs dos exemplos compostos (p. 35) conferem, mas `getInfo` não lê o template de recorrência.
8. **Um só template Pix (R12).** O manual não diz. Recomendado: um só, por clareza para o pagador.
9. **Campos Pix Saque (26-03, fss, p. 11) e CEP (61).** Não são lidos como campos; o CEP só confere o tamanho.
10. **Reflexão e XOR final do CRC (R9).** O manual dá o polinômio e o valor inicial (p. 10, nota 10). A reflexão e o XOR final vêm do nome do CRC e dos exemplos impressos (todos batem). A `dr-a15` também os diz, mas é Tier 2.

