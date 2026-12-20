import Brasil.Normalise
import Brasil.WeightedSum

/-!
PIS/PASEP (pis.R1-R9, spec/domains/pis/rules.en.md). One check digit at position 11.
pis.R6 rejects all-same values (contract rejectAllSame); for PIS only `00000000000`
passes the check digit among them, so this is the same as rejecting that value.
-/

namespace Brasil.Pis

open Brasil Brasil.WeightedSum

/-- pis.R1, R2: 11 ASCII digits after the separators `.`, `-` and space are removed. -/
def canonical (cs : List Char) : Option (List Char) :=
  Brasil.canonical [' ', '.', '-'] false [11] (fun _ c => isDigitChar c) cs

/-- pis.R3, R4: DV at position 11, weights 3,2,9,8,7,6,5,4,3,2 on positions 1-10. -/
def dv : Desc :=
  { target := 11, inputs := [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], charValue := .digit,
    weights := [3, 2, 9, 8, 7, 6, 5, 4, 3, 2], product := .plain, modulus := 11,
    valueKind := .complement, map := [(10, .char '0'), (11, .char '0')] }

/-- pis.R5, R6 on canonical digits. -/
def validDigits (l : List Char) : Bool :=
  !allSame l && accepts dv l .permissive

/-- pis.R1-R6: is `s` a valid PIS/PASEP number? -/
def isValid (s : String) : Bool :=
  match canonical s.toList with
  | some l => validDigits l
  | none => false

/-- pis.R7 -/
def format (s : String) : Except Kind String :=
  match canonical s.toList with
  | some l => .ok (maskChars "ddd.ddddd.dd-d" l)
  | none => .error .invalidInput

/-- pis.R8 -/
def parse (s : String) : Except Kind String :=
  match canonical s.toList with
  | some l => .ok (String.ofList l)
  | none => .error .invalidInput

/-- pis.R9. Deterministic: the base 1002723088 with its check digit. -/
def generateChars : List Char := fill [dv] ("1002723088".toList ++ ['0'])

/-- pis.R9: the generated number, with the `ddd.ddddd.dd-d` mask when `formatted`. -/
def generate (formatted : Bool) : String :=
  if formatted then maskChars "ddd.ddddd.dd-d" generateChars else String.ofList generateChars

end Brasil.Pis
