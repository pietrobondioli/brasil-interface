## Source gaps (they block an `official` label)

| Gap | Affects | Next step |
|---|---|---|
| The book states 285 groups and 673 classes (tables 2.1 and 1.6). The 1,332 subclass codes it prints give 283 groups and 671 classes. The gap is exactly the groups 47.9 and 70.1 and the classes 47.90-3 and 70.10-7, which have no subclass in the book. Whether the totals were carried over from CNAE 2.0 is not checked (DEC-212) | The totals in the rules and docs. No table row: the table is at subclass level | Find an errata or ask IBGE/CONCLA. Until then, say only the counts that check |
| Version 2.2 codes in the book's correspondence tables (4.1, 4.2) that the 2.3 list does not have | `cnae.get` and `cnae.isValid` give none or false for them | None: the 2.3 list is the rule (DEC-124). They stay out |

## Rows out of the table

Rows of the saved book with no row in `spec/data/cnae.json`. `spec/tools/cnae_data.py` checks this set.

| Code | Reason |
|---|---|
| 1610201, 1610202 | Version 2.2 code, replaced in 2.3 (book table 4.2) |
| 1822900 | Version 2.2 code, not in the 2.3 list (book table 4.2) |
| 4541205 | Version 2.2 code, replaced in 2.3 (book table 4.2) |
| 4713001, 4713003 | Version 2.2 codes, replaced in 2.3 (book table 4.2) |
| 5611202 | Version 2.2 code, replaced in 2.3 (book table 4.2) |
| 9609201 | Version 2.2 code, not in the 2.3 list (book table 4.2) |

The API's other fields (`classe`, `atividades`, `observacoes`, the hierarchy names) are out: no rule uses them.

## Titles that differ from the book (DEC-212)

The table keeps the API text (DEC-213). These 16 codes do not match the book's title. Thirteen differ in wording. Three (1621800, 2710402, 4789004) show a code on the matched line, so the book's title for them is elsewhere and was not compared.

| Code | API text | Book text |
|---|---|---|
| 0162801 | SERVIÇO DE INSEMINAÇÃO ARTIFICIAL DE ANIMAIS | Serviço de inseminação artificial em animais |
| 1412601 | CONFECÇÃO DE PEÇAS DE VESTUÁRIO, EXCETO ROUPAS ÍNTIMAS E AS CONFECCIONADAS SOB MEDIDA | Confecção de peças do vestuário, exceto roupas íntimas e as confeccionadas sob (the title goes on to the next line) |
| 1621800 | FABRICAÇÃO DE MADEIRA LAMINADA E DE CHAPAS DE MADEIRA COMPENSADA, PRENSADA E AGLOMERADA | not compared (the matched line shows the code) |
| 2710402 | FABRICAÇÃO DE TRANSFORMADORES, INDUTORES, CONVERSORES, SINCRONIZADORES E SEMELHANTES, PEÇAS E ACESSÓRIOS | not compared (the matched line shows the code) |
| 4759899 | COMÉRCIO VAREJISTA DE OUTROS ARTIGOS DE USO PESSOAL E DOMÉSTICO NÃO ESPECIFICADOS ANTERIORMENTE | Comércio varejista de outros artigos de uso doméstico não especificados anteriormente |
| 4789004 | COMÉRCIO VAREJISTA DE ANIMAIS VIVOS E DE ARTIGOS E ALIMENTOS PARA ANIMAIS DE ESTIMAÇÃO | not compared (the matched line shows the code) |
| 5310502 | ATIVIDADES DE FRANQUEADAS DO CORREIO NACIONAL | Atividades de franqueadas e permissionárias do Correio Nacional |
| 5819100 | EDIÇÃO DE CADASTROS, LISTAS E DE OUTROS PRODUTOS GRÁFICOS | Edição de cadastros, listas e outros produtos gráficos |
| 5829800 | EDIÇÃO INTEGRADA À IMPRESSÃO DE CADASTROS, LISTAS E DE OUTROS PRODUTOS GRÁFICOS | Edição integrada à impressão de cadastros, listas e outros produtos gráficos |
| 6110802 | SERVIÇOS DE REDES DE TRANSPORTES DE TELECOMUNICAÇÕES - SRTT | Serviços de redes de transporte de telecomunicações - SRTT |
| 7319001 | CRIAÇÃO ESTANDES PARA FEIRAS E EXPOSIÇÕES | Criação de estandes para feiras e exposições |
| 8291100 | ATIVIDADES DE COBRANÇAS E INFORMAÇÕES CADASTRAIS | Atividades de cobrança e informações cadastrais |
| 8640213 | SERVIÇOS DE LITOTRIPCIA | Serviços de litotripsia |
| 8690902 | ATIVIDADES DE BANCO DE LEITE HUMANO | Atividades de bancos de leite humano |
| 9001999 | ARTES CÊNICAS, ESPETÁCULOS E ATIVIDADES COMPLEMENTARES NÃO ESPECIFICADAS ANTERIORMENTE | Artes cênicas, espetáculos e atividades complementares não especificados |
| 9529101 | REPARAÇÃO DE CALÇADOS, DE BOLSAS E ARTIGOS DE VIAGEM | Reparação de calçados, bolsas e artigos de viagem |

## Records with spaces the API serves

`1091102`, `2550102`, `4711301` and `5611205` have a double space or a trailing space in `descricao`. The table keeps them (DEC-213).
