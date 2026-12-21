# Inscrição Estadual spike, Phase 1 (27 UFs)

Date: 2026-12-19. Scope: research only. No repo changed, nothing pushed, no PR, nothing published.

## TL;DR

- **No state act that sets the check digit was read in full for any UF.** Format or prefix text exists in an act for AL, BA, GO and MT. RO has a check-digit rule in IN 8/2000 Anexo I, read only through a search excerpt. The rest rely on the SINTEGRA printouts (state roteiros, printed 2023) or state calculation pages that cite no act. This is the main gap for the catalog's "official source + page" rule.
- **Disagreements are real for 10 of the 13 states on the list**, plus BA, which was not on it. PE, RR and MG: no disagreement found. Most disagreements are v1 against the printout, not printout against an act.
- **Recommended winners:** state act in force, then the state's current page (live SINTEGRA or a SEFAZ roteiro), then the 2023 printout, then v1 code and v1 doc comments. Section 3 has the call for each disagreement.
- **v1 has real check-digit bugs:** DF (second digit weights), RO (remainder 0). Also BA (9-digit module selector), and gaps that let invalid numbers pass: TO type codes, MA prefix 12, GO prefixes, and a stale strategy in SP and TO. Several v1 doc examples are wrong. Section 5.
- **Not plain mod-11 for everyone.** This matters for the "generic mod-11 library" in G4. RR uses mod 9. MG uses digit sums. AP uses a p and d table. SP uses remainder mod 10. PE CACEPE and BA use other rules. Section 2 marks each one.

## 1. Method and sources

- **Bundled PDFs** (`packages/utils/docs/inscricao-estadual/ref/`) are browser printouts of `https://www.sintegra.gov.br/Cad_Estados/cad_XX.html`, dated 9/13/23. They are the SINTEGRA roteiros, not state laws. Some headers say "Estado do Acre" (RO, RS, PI, RN): a copy error in the printout, not a content error. I read RO and BA myself with the Read tool.
- **Live SINTEGRA pages** were read through WebFetch summaries, not byte by byte. They match the printouts except MS (prefix 50 added) and PA (prefixes 75 to 79 added).
- **v1 modules** (`packages/utils/src/core/inscricao-estadual/`) were read and their logic was replicated in Python (`python3 -I`). I did not run the TypeScript.
- **Official acts** were searched with WebSearch and fetched. Several state hosts failed (TLS, DNS or blocked). Each failure is listed under its state.
- **Checked by hand, not only by helpers:** RO printout (remainder 0 gives 1), BA printout pp.2 to 3 (9-digit selector is the second digit), DF weights array, the v1 path for RO remainder 0, AC doc example arithmetic (valid), SP and TO `decideStrategy`, the missing TO type-code check, the missing MA prefix check.

## 2. Source matrix

Legend: **UNC** = not confirmed against an act. "Printout" = bundled SINTEGRA PDF. "Live" = live SINTEGRA page (2026, via WebFetch summary). Mod 11 complement means: remainder 0 or 1 gives 0, otherwise 11 minus remainder. Examples are the ones printed in the named source, or the v1 spec when noted.

| UF | Format (length, prefix, mask) | Check digit (printout unless noted) | Official act (what I could read) | SINTEGRA page | Disagreement | Test vector |
|---|---|---|---|---|---|---|
| AC | 13 = 11 + 2 DV. Starts `01`. Mask 2-3-3/3-2 | DV1 w 4,3,2,9,8,7,6,5,4,3,2; DV2 w 5,4,3,2,9,8,7,6,5,4,3,2 (on base + DV1); mod 11, 10 or 11 gives 0 | UNC. Portaria SEFAZ-AC 604/2025 (normasbrasil ac_485320): no format or DV text. legis.ac.gov.br: TLS fail | Acre.pdf p.1 | None. v1 doc says `01.004.823/001-12` is false: it is valid | `01.004.823/001-12` (0100482300112) |
| AL | 9 = `24` + X + 5 + DV. X is 0, 3, 5, 7, 8 in printout | w 9..2 on 8 digits; S x 10 mod 11; 10 gives 0 (same as complement) | IN SEF 17/2007 arts 5-8, 60-80 (legisweb 117715): the number stopped encoding taxpayer type from 2 Jul 2007. No DV text. Decreto 3.481/2006 art 34 | Alagoas.pdf p.1 | X digit: printout list vs v1 (any). IN 17/2007 supports v1 | `240000048` (S=58, DV 8) |
| AM | 9 = 8 + DV, no prefix. Mask 2-3-3-1 (printout and v1 doc) | w 9..2 on 8. If S < 11: DV = 11 - S. Else complement mod 11 | UNC. Resolução GSEFAZ 23/2004 (normasbrasil am_119258): no DV text | Amazonas.pdf p.1 | Mask: v1 code and spec use 8-1. All-zero base: printout gives 11 (no digit), v1 gives 0 | none printed. v1 doc `85.592.747-0` (855927470) |
| AP | 9 = `03` + 6 + DV. Digits 1-2 must be 03 | w 9..2 on `03` + 6 digits, plus p from a range table: 03000001 to 03017000 gives p=5, d=0; 03017001 to 03019022 gives p=9, d=1; from 03019023 gives p=0, d=0. DV = 11 - ((p+S) mod 11); 10 gives 0; 11 gives d | UNC. RICMS-AP Decreto 2.269/1998 named in search, not read | Amapá.pdf p.1 | None printout vs v1. v1 doc says 855927470 is valid, but it lacks `03` | `030123459` (S=79, DV 9) |
| BA | 8 = 6 + 2 DV, or 9 = 7 + 2 DV. Printout prints DV after a dash | 8-digit: **first** digit 0,1,2,3,4,5,8 gives mod 10, 6,7,9 gives mod 11. DV2 w 7..2 on 6; DV1 w 8..2 on 6 + DV2. 9-digit: **second** digit selects the module. DV2 w 8..2 on 7; DV1 w 9..2 on 7 + DV2. mod 10: 10 gives 0 | Decreto 13.780/2012 (RICMS-BA) art 12 I-II (7 + 2 format, no DV rule), legisweb 239695. SEFAZ-BA DV page (sefaz.ba.gov.br/.../calculo-dv): TLS fail twice | Bahia.pdf pp.1-3 | **9-digit selector.** Printout pp.2-3 say second digit (worked example 1000003-06). v1 BA.ts reads the first digit. v1 accepts 600000311; printout expects 600000356 | `123456-63`, `612345-57`, `1000003-06` |
| CE | 9 = 8 + DV. Mask 8-1 | w 9..2; mod 11 complement | UNC. IN SEFAZ-CE 88/1989 art 10 (snippet only): 9 digits | cad_CE p.1 | None found | `060000015` (printed `06000001-5`) |
| DF | 13 = 11 + DV1 + DV2. Layout `07 300001 001 - DD` | DV1 w 4,3,2,9,8,7,6,5,4,3,2 on 11; DV2 w 5,4,3,2,9,8,7,6,5,4,3,2 on 12 (11 + DV1); mod 11 complement | UNC. Lei 1.254/1996 and Decreto 18.955/1997 arts 20-32 (snippets only) | cad_DF pp.1-2 (diagram; live page holds images only) | **v1 bug:** DF.ts second array has 11 weights, so DV1 gets weight 5. Wrong DV2 whenever DV1 is not 0 | `0730000100109` (DV1 0, DV2 9) |
| ES | 9 = 8 + DV. Mask 8-1 | w 9..2; mod 11; remainder under 2 gives 0 | UNC. RICMS-ES Decreto 1.090-R/2002: IE chapter not read | cad_ES p.1 | None found | `999999990` (S=396, DV 0) |
| GO | 9 = 8 + DV. Mask 2-3-3-1. Prefix 10 or 20 (companies), 11 (individuals) | w 9..2; mod 11 complement. **Roteiro adds:** remainder 1 gives DV 1 for bases 10103105 to 10119997; base 11094402 accepts 0 or 1 | IN SEF/GSF 946/2009 art 39 (format; DV not read, 176k chars). **IN GSE 1.535/2022 art 1** (21/10/2022) changes art 39 I: prefix 10 or 20 (PJ), 11 (PF). appasp.economia.go.gov.br/legislacao/arquivos/secretario/IN/IN_1535_2022.htm. Roteiro goias.gov.br/economia/?p=28618: no legal basis | cad_GO p.1 | **DV:** roteiro vs printout (remainder 1). **Prefix:** IN 1.535 (10, 11, 20) vs roteiro (10, 11, 15) vs printout (10, 11, 20-29). v1 accepts any prefix; its spec has `157532658` (prefix 15) | `10.987.654-7` (roteiro example, S=202, DV 7) |
| MA | 9 = 8 + DV. **Prefix 12 mandatory** | w 9..2; mod 11 complement | UNC. Portaria GABIN 146/2025: suspension only, no format. SEFAZ-MA news 24/07/2026 (via COAD, secondary) confirms 9 digits and prefix 12 | cad_MA p.1 | v1 does not check prefix 12. v1 doc `301188327` (prefix 30) says valid | `120000385` (S=50, DV 5) |
| MG | 13 = A(3) + B(6) + C(2) + D1 + D2. Mask ###.###.###/#### | D1: insert 0 after 3 digits; weights 1,2 alternating; sum the digits of each product; D1 = (10 - s mod 10) mod 10. D2: 11 base + D1, w 3,2,11,10,9,8,7,6,5,4,3,2; mod 11 complement | UNC. SEF-MG IN SRE 03/1991: no IE format or DV rule | cad_MG pp.1-2 | None between printout and v1. v1 "unchecked" note is now closed. MG.ts mask doc example is wrong (code is right) | `062.307.904/0081` (`0623079040081`, D1 8, D2 1) |
| MS | 9 = 8 + DV. Mask 8-1 | w 9..2; mod 11 complement | UNC. Decreto 14.644/2016: no rule. Regulamento 004/2016 annex (no IE rule seen). NT 2015.003: no rule | cad_MS p.1 (2023). Live (2026) | **Prefix:** printout and v1 accept 28. Live page accepts 28 or 50. v1 doc `301188327` (prefix 30) says valid | `28040538-3` (v1 spec) |
| MT | 11 = 10 + DV. Mask 10-1 (`0013000001-9`) | w 3,2,9,8,7,6,5,4,3,2; mod 11 complement | Portaria SEFAZ-MT 86/2023 (legisweb 445401): **9 digits** (8 + DV). Portaria SEFAZ-MT 59/2025 art 8 §1 (normasbrasil mt_476620): 9 digits. LegisWeb says 86/2023 revoked by Portaria 93/2025 (legisweb 479521): text not read | cad_MT p.1 | **Length:** printout, live and v1 say 11. Both portarias say 9. Current status unclear | `0013000001-9` (DV 9) |
| PA | 9 = 8 + DV. Mask 2-6-1 (`15-487790-5`) | w 9..2; mod 11 complement | UNC. SEFA-PA calculation page timed out twice. Lei 3836/2024 (search only, not read) | cad_PA p.1 (2023). Live (2026) | **Prefix:** printout and v1 accept 15 only. Live page accepts 15 and 75 to 79 | `15999999-5` (S=292, DV 5) |
| PB | 9 = 8 + DV. Mask 8-1 | w 9..2; mod 11 complement | UNC. SER/PB inscrição page: no rule. Decreto 28.059/2007: layout only | cad_PB p.1 | None | `06000001-5` (S=50, DV 5) |
| PE | eFisco: 9 = 7 + 2 DV, mask `XXXXXXX-DD`. CACEPE (historical): 14 = 13 + 1 DV | eFisco: DV1 w 8..2 on 7; DV2 w 9..2 on 8 (7 + DV1); remainder 0 or 1 gives 0. CACEPE: w 5,4,3,2,1,9,8,7,6,5,4,3,2 on 13; d = 11 - r; if d > 9, d - 10 | UNC. SEFAZ-PE calculation page (sefaz.pe.gov.br/Servicos/sintegra): eFisco rule, cites no act. Portaria SF 185/2002: no DV text. Decreto 44.650/2017 (RICMS-PE arts 104-112-B): search only | Pernambuco.pdf pp.1-3 (both formats) | No disagreement found between sources. The task's premise is not confirmed. v1 has no 14-digit CACEPE rule. v1 doc says 10-digit `292.33583-00` is valid | `0321418-40` (SEFAZ-PE and SINTEGRA) |
| PI | 9 = 8 + DV. Mask 8-1 | w 9..2; mod 11 complement | UNC. SEFAZ-PI not reached. Decreto 20.939/2022: snippet only | Piaui.pdf p.1 | None found. v1 doc `00130000019` (11 digits) says valid | `012345679` (S=112, DV 9) |
| PR | 10 = 8 + 2 DV. Mask 8-2 (`12345678-50`) | DV1 w 3,2,7,6,5,4,3,2 on 8; DV2 w 4,3,2,7,6,5,4,3,2 on 8 + DV1; mod 11, 10 or 11 gives 0 | UNC. Calculation page SEFA-PR (fazenda.pr.gov.br/Pagina/calculo-digito-verificador): same rule, cites no act | cad_PR pp.1-2 | None | `12345678-50` (SEFA-PR example) |
| RJ | 8 = 7 + DV. Mask 2-3-2-1 (`12.345.67-4`) | w 2,7,6,5,4,3,2 on 7; mod 11; remainder 0 or 1 gives 0 | UNC. SEFAZ-RJ cadastro manual: fetch returned an IP block. Resolução SEFAZ 720/2014 Anexo I: search only | cad_RJ p.1 | None found. v1 doc `00130000019` (11 digits) says valid | `12.345.67-4` (v1 README) |
| RN | Case 1: 9 = 8 + DV (`XX.XXX.XXX-D`). Case 2: 10 = 9 + DV (`XX.X.XXX.XXX-D`). Both start `20` | Case 1: w 9..2 on 8. Case 2: w 10..2 on 9. r = (S x 10) mod 11; r = 10 gives 0 | UNC. Lei 10.555/2019 and Decreto 29.122/2019: search only | cad_RN pp.1-2 | None on DV. v1 README header "Módulo 10" should say mod 11. v1 doc `292.33583-00` says valid; it does not start with 20 | `20.040.040-1`, `20.0.040.040-0` |
| RO | 14 = 13 + 1 DV. No prefix. v1 masks 13-1 | w 6,5,4,3,2,9,8,7,6,5,4,3,2 on 13; DV = 11 - r; if 10 or 11, subtract 10. So **r = 0 gives 1, r = 1 gives 0** | IN GAB/CRE 8/2000 (SEFIN-RO) art 3 and Anexo I (remainder rule from a search excerpt; annex PDF returned 404). Decreto 9.158/2000 (normasbrasil ro_159526): revoked per that page by Decreto 21.503/2016 | Rondonia.pdf pp.1-2 (read: r = 0 gives 1) | **v1 bug:** r = 0 gives 0. ModAlg default maps 11 to "0" and RO.ts passes no transform | `0000000062521-3` (S=74, DV 3) |
| RR | 9 = `24` + 6 + DV. Mask 8-1 | w 1..8 on 8; DV = S mod 9 (no 10 or 11 case) | UNC. Portaria GAB/SEFAZ 153/1999 (legisweb 161428): text says "onze números" but gives a 9-digit example. Decreto 9.408-E/2008: no formula | cad_RR p.1 | None between printout and v1. Official formula not found | `240061536` (S=105, DV 6) |
| RS | 10 = 3 + 6 + DV. Mask 3/7 | w 2,9,8,7,6,5,4,3,2 on 9; mod 11; 10 or 11 gives 0 | UNC. Decreto 37.699/1997 (RICMS) Livro II (normasbrasil rs_153105): not opened. Lei 8.820/1989 arts 38-41 (cited by Receita RS) | cad_RS p.1 | None found | `2243658792` (S=207, DV 2) |
| SC | 9 = 8 + DV. Mask 3.3.3 | w 9..2; mod 11 complement | UNC. Portaria SEF 375/2003 (normasbrasil sc_161777): no formula | cad_SC p.1 | None | `251.040.852` (S=119, DV 2) |
| SE | 9 = 8 + DV. Mask 8-1 | w 9..2; mod 11 complement | UNC. Portaria SEFAZ 818/2002 art 1 (legisweb 164889; fetch summary): excludes "dígitos identificadores (1, 5 ou 8)" before the IE. Lei 3.796/1996: not opened | cad_SE p.1 | None on DV. Open question on the 1, 5, 8 exclusion | `27123456-3` (S=151, DV 3) |
| SP (industrial) | 12. DVs at positions 9 and 12. Mask 3-3-3-3 | DV1 (pos 9): w 1,3,4,5,6,7,8,10 on pos 1 to 8; r mod 11; **DV = r mod 10** (not complement). DV2 (pos 12): w 3,2,10,9,8,7,6,5,4,3,2 on pos 1 to 11; same | UNC (act). Rule on the SEFAZ-SP routine page (portal.fazenda.sp.gov.br/servicos/icms/Paginas/sintegra-rotina-consistencia.aspx, updated 05/01/2012). No numbered act | cad_SP pp.1-2 | None between v1 and printout. Printout typo: step b says (118); its sum is 125 | `110.042.490.114` (DV1 0, DV2 4) |
| SP (rural) | 13 = `P` + 12. Printout pattern P-0MMMSSSSD000. Mask `P-0MMM.SSSS.D/000` | DV at pos 10 on `0MMMSSSS`: w 1,3,4,5,6,7,8,10; same remainder rule. P gets no weight | UNC (act). Portaria CAT 17/2003 (revoked from 2012 by CAT 153/11): its example fails the current rule. Portaria CAT 92/1998: no rule | cad_SP p.2 | Example fails. Printout final line has an extra 0 (14 characters) | `P-01100424.3/002` (DV 3, S=91) |
| TO | 11 = 2 + 2 type + 6 + DV. Type 01, 02, 03 or 99 | DV over positions 1, 2, 5 to 10; w 9..2; remainder under 2 gives 0; else 11 - r | UNC. Portaria SEFAZ-TO 676/2002 (search snippet): dtri.sefaz.to.gov.br does not resolve. www2.sefaz.to.gov.br: no connection | cad_TO p.1 | **Type codes:** v1 accepts any. v1 doc `00130000019` (type 13) says valid. **9-digit:** v1 uses 8 digits, w 9..2; snippet says 6 digits (1, 2, 5, 6, 7, 8). Unresolved | `29 01 022783 6` (`29010227836`, S=170, DV 6) |

## 3. Disagreements and recommended winners

| # | UF | What differs | Recommended winner | Why | Still open |
|---|---|---|---|---|---|
| 1 | RO | Remainder 0: printout and IN 8/2000 give DV 1. v1 gives 0 | **Printout / IN 8/2000.** Fix `RO.ts` (transform `11: "1"`). Leave the ModAlg default | State text agrees in two places. v1 applies a generic default | IN 8 annex read directly. Whether Decreto 21.503/2016 changed the rule |
| 2 | BA | 9-digit module: printout uses the second digit, v1 uses the first | **Second digit** | Printout pp.2-3 say so and its worked example depends on it. v1 README headings say "primeiro", so v1 copied the README, not the roteiro | SEFAZ-BA DV page (TLS fail) |
| 3 | GO | DV at remainder 1 (roteiro gives 1 in a range; printout gives 0) and base 11094402 | **Roteiro, provisionally** | Only source with the exception cases. The printout has no list of them, so it rejects numbers the roteiro accepts | Roteiro has no legal basis. Which rule the live CCE validator uses |
| 4 | GO | Prefixes: IN 1.535/2022 (10, 11, 20), roteiro (10, 11, 15), printout (10, 11, 20 to 29). v1 accepts all | **IN 1.535/2022** | Binding and newest (21/10/2022) | Whether prefix 15 and 20 to 29 numbers are still valid. Enforcing it rejects existing numbers, so it is your call |
| 5 | MS | Prefix 50 on the live page only | **Live page** (confirm first) | Newest state text. Not an act | Confirm with SEFAZ-MS before shipping |
| 6 | PA | Prefixes 75 to 79 on the live page only | **Live page** (confirm first) | Same as MS | Confirm with SEFA-PA |
| 7 | MT | Length: 11 (printout, live, v1) vs 9 (Portaria 86/2023 and 59/2025) | **The portaria, once its status is known.** Do not change v1 yet | Binding act. But Portaria 93/2025 may have revoked 86/2023 | Read Portaria 93/2025 text |
| 8 | TO | v1 accepts any type code in positions 3 and 4 | **Printout list** (01, 02, 03, 99) | Only text I could read | Portaria 676/2002 |
| 9 | TO | 9-digit format: v1 (8 digits, w 9..2) vs snippet (6 digits) | **No winner.** Keep 9-digit vectors out of the official set | Neither source read | Portaria 676/2002 or the SEFAZ-TO page |
| 10 | SP rural | CAT 17/2003 example (DV 5) vs current printout rule (DV 1) | **Current printout rule** | CAT 17/2003 is revoked (2012). The example cannot be a test vector | A current SEFAZ-SP act for producer registration |
| 11 | AL | Printout lists type digit X as 0, 3, 5, 7, 8. v1 accepts any | **IN 17/2007** (v1 is right) | Later binding act: from 2 Jul 2007 the number no longer encodes type | Printout list is stale |
| 12 | AM | Mask: printout and v1 doc say 2-3-3-1. v1 code and spec use 8-1 | **2-3-3-1** | Printout and v1's own doc agree. Display only | None |
| 13 | AM | All-zero base: printout gives 11 (no digit). v1 gives 0 | **Reject as invalid** | No check digit exists under the printed rule, so 0 is not a valid answer | Your call (validation rule) |
| 14 | DF | Second DV weights: printout has 12 weights, v1 has 11 | **Printout** | Only text with the rule. v1 is wrong | SEF-DF text, if one exists |
| 15 | MA | Prefix 12: printout and SEFAZ-MA news require it. v1 does not check | **Enforce prefix 12** | State text agrees. This is a validation gap, not a style choice | None |
| 16 | PE | Premise: SINTEGRA and the state act disagree | **Not found** | No act read. Printout and SEFAZ-PE page agree | Find the DOE text |
| 17 | MG | Premise: disagreement on the first check digit | **Not found.** Printout and v1 agree | v1 "unchecked" note is obsolete | None |
| 18 | RR | Premise: disagreement | **Not found.** Printout and v1 agree on 15 samples | Official formula not found. Portaria 153/1999 "onze números" conflicts with its own 9-digit example | Official formula |
| 19 | CE, ES, PB, RS, SC, SE | No disagreement found | Printout (= v1) | No act read for any of them | Official acts |

## 4. SP rural (P prefix)

- Format: `P` + 12 digits. Printout pattern `P-0MMMSSSSD000`. The check digit is at position 10 of the 13 characters. It is computed on `0MMMSSSS` (8 digits, the first 0 included), weights 1,3,4,5,6,7,8,10, remainder rule as the industrial DV1.
- Printed example `P-01100424.3/002` passes (DV 3). Matches v1 on the spec vector `P011004243002`.
- The printout's trailing `000` is not fixed. Both printed examples end in `002`.
- **Old example fails:** Portaria CAT 17/2003 `P-0462.0001.5/000` computes DV 1, not 5. Its act is revoked. Not usable as a vector.
- **v1 code problems (read, not run):** the rural mask regex `/^(\d{1})(\d{8})(\d{1})(\d{3})$/` (`SP.ts:293`) cannot match a value that starts with `P`. `decideStrategy` (`SP.ts:13-24`) keeps the previous strategy for any length other than 12 or 13.
- Industrial SP matches the printout on all spec vectors. Printout example `110.042.490.114` passes.

## 5. v1 bugs and doc errors (not changed here)

Code (check digit):
1. `DF.ts:18-20`: `SECOND_VERIFIER_DIGIT_WEIGHTS` has 11 entries. DV1 gets weight 5. Wrong DV2 whenever DV1 is not 0. Spec only uses DV1 = 0 cases, so tests miss it.
2. `RO.ts:145` with `ModAlg.ts` default `{10: "0", 11: "0"}`: remainder 0 gives DV 0. Printout gives 1. Fix in `RO.ts`, not ModAlg (RS, SC, SE need `11 -> "0"`).
3. `BA.ts:223-235` `getCase` reads `cleanedValue[0]` for 9-digit numbers. Printout reads the second digit.

Code (validation gaps):
4. `TO.ts`: no check of type codes in positions 3 and 4 (01, 02, 03, 99).
5. `MA.ts`: no check of prefix 12.
6. `GO.ts`: no prefix check (helper read; not run).
7. `SP.ts:13-24` and `TO.ts:11-21`: `decideStrategy` keeps the stale strategy for other lengths (read; not run). Results depend on call order.
8. `AM.ts:17-18` mask is 8-1, doc and printout say 2-3-3-1 (spec `AM.spec.ts:36` also uses 8-1). All-zero base is accepted.

Doc comments (examples that are wrong):
- `AC.ts:44`: `01.004.823/001-12` says false. It is valid (I checked: DV1 1, DV2 2).
- `AP.ts:40`: `855927470` says true. It needs prefix `03`.
- `PE.ts:41,43`: 10-digit `292.33583-00` and `2923358300` say true. PE eFisco is 9 digits.
- `PI.ts`, `RJ.ts`: `00130000019` (11 digits) says true.
- `RN.ts`: `292.33583-00` says true. It does not start with 20.
- `MA.ts:39` and `MS.ts:41`: `301188327` says true. Prefix 30 fails both printout rules.
- `TO.ts:45`: `00130000019` says true. Type 13 is not in the list.
- `MG.ts`: mask example for `0195472653884` is wrong (code is right).
- RN README: "Módulo 10" should say mod 11.

## 6. Open questions

Priority order for Phase 2:

1. **RO:** read IN 8/2000 Anexo I from the DOE of 05/10/2000 (the PDF returned 404). Check whether Decreto 21.503/2016 changed the 13 + 1 structure or the DV.
2. **BA:** read the SEFAZ-BA DV page or the SEFAZ-hosted Decreto 13.780/2012 PDF. Confirm the second-digit selector for 9-digit numbers.
3. **GO:** which rule the live CCE applies at remainder 1. Legal basis of the roteiro. Whether prefixes 15 and 20 to 29 are valid. Read IN 946/2009 art 39 in full.
4. **MT:** Portaria SEFAZ-MT 93/2025 text (iomat.mt.gov.br). Is the current number 9 or 11 digits? Which prefix?
5. **MS and PA:** confirm the new prefixes (50; 75 to 79) with SEFAZ-MS and SEFA-PA.
6. **TO:** Portaria SEFAZ-TO 676/2002 (host does not resolve). Settles the type codes and the 9-digit format.
7. **SP:** a current SEFAZ-SP act for the industrial 12-digit DV and for the producer P format. CAT 141/2010 and CAT 153/2011 are named but not read for format.
8. **PE:** the DOE text for the eFisco DV and the CACEPE rule. RICMS-PE Decreto 44.650/2017 arts 104 to 112-B (search only).
9. **SE:** full text of Portaria 818/2002 art 1. Do the identifying digits 1, 5, 8 apply to the IE?
10. **RR:** the official DV formula. Portaria 153/1999 says "onze números" with a 9-digit example.
11. **AC, AP, AM, CE, ES, PB, RS, SC, PI, RJ, RN:** no state act read for the DV. Priority: RICMS or IE chapter text for each (AC RICMS, AP Decreto 2.269/1998, RS Decreto 37.699/1997 Livro II, ES RICMS Decreto 1.090-R/2002, RN Lei 10.555/2019, PI Decreto 20.939/2022).
12. **RJ:** cadastro manual through another route (the portal blocked the fetch). Resolução SEFAZ 720/2014 Anexo I.
13. **Live pages:** verbatim check of the live SINTEGRA pages. Today they were only read as WebFetch summaries. MS and PA changed since 2023, so the printouts are already stale for them.
14. **Printout dates:** all bundled printouts are 2023. Refresh before the catalog freeze, and keep the printouts with their print date as provenance.

## 7. What this means for the catalog (Phase 2)

- Ten UFs use the same shape: 8 base digits plus 1 DV, weights 9..2, mod 11 complement (CE, ES, GO, MA, MS, PA, PB, PI, SC, SE). AM is the same shape with one extra branch for sums under 11. These can share the generic mod-11 library from G4. MT (10 base digits, weights 3,2,9..2) and RS (9 base digits, weights 2,9..2) are close but need their own weight tables.
- Outside that family, each needs its own rule: RR (mod 9, weights 1..8), MG (digit sums, D1 mod 10), AP (p and d table), SP (remainder mod 10, rural DV at position 10), BA (mod 10 or 11 by selector digit), RN (r = S x 10 mod 11, 10 gives 0), AL (S x 10 mod 11, same as complement), PE CACEPE (d > 9 subtracts 10), RO (remainder 0 gives 1, unlike the rest), DF (two DVs with 12 weights), TO (positions 3 and 4 skipped).
- Every catalog entry needs an act or roteiro reference. Today most entries would say "SINTEGRA printout (2023), act UNC". That is an honest state of the sources, and it should show in the catalog rather than be hidden.
