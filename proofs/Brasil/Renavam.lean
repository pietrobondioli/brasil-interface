import Brasil.Normalise
import Brasil.WeightedSum

/-!
RENAVAM (renavam.R1-R8, spec/domains/renavam/rules.en.md). One check digit at position 11,
from `times10-remainder`. A 9-digit historical code is padded with `00` (renavam.R3).
-/

namespace Brasil.Renavam

open Brasil Brasil.WeightedSum

/-- renavam.R1-R4: 9 or 11 digits after removing the ASCII space; 9 are padded with `00`. -/
def canonical (cs : List Char) : Option (List Char) :=
  match Brasil.canonical [' '] false [9, 11] (fun _ c => isDigitChar c) cs with
  | some l => if l.length = 9 then some ('0' :: '0' :: l) else some l
  | none => none

/-- renavam.R5, R6: DV at position 11, weights 3,2,9,8,7,6,5,4,3,2; DV = (s * 10) mod 11, 10 gives 0. -/
def dv : Desc :=
  { target := 11, inputs := [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], charValue := .digit,
    weights := [3, 2, 9, 8, 7, 6, 5, 4, 3, 2], product := .plain, modulus := 11,
    valueKind := .times10Remainder, map := [(10, .char '0')] }

/-- renavam.R1-R6: is `s` a valid RENAVAM code? -/
def isValid (s : String) : Bool :=
  match canonical s.toList with
  | some l => accepts dv l .permissive
  | none => false

/-- renavam.R8. Deterministic: the base 0123456789 with its check digit. -/
def generate : String :=
  String.ofList (fill [dv] ("0123456789".toList ++ ['0']))

end Brasil.Renavam
