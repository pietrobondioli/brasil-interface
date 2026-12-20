import Brasil.Generated.Data
import Brasil.Normalise
import Brasil.WeightedSum

/-!
Voter ID (voterId.R1-R14, spec/domains/voterId/rules.en.md). Two check digits with a
remainder map (`remainder`, 10 gives 0). SP (01) and MG (02) have a strict mode that
accepts remainder 0 only as 1 (C-MODE-1).
-/

namespace Brasil.VoterId

open Brasil Brasil.WeightedSum

/-- voterId.R1, R2: 12 ASCII digits after removing the ASCII space. -/
def canonical (cs : List Char) : Option (List Char) :=
  Brasil.canonical [' '] false [12] (fun _ c => isDigitChar c) cs

/-- The SP and MG rule (voterId.R7): remainder 0 is `strict 1`, `permissive 0 or 1`. -/
def spMg : Rule :=
  { cond := { positions := [9, 10], values := ["01", "02"] },
    map := [(0, Accept.modes '1' ['0', '1'])] }

/-- voterId.R5: DV1 at position 11, weights 2..9 on positions 1-8. -/
def r5 : Desc :=
  { target := 11, inputs := [1, 2, 3, 4, 5, 6, 7, 8], charValue := .digit,
    weights := [2, 3, 4, 5, 6, 7, 8, 9], product := .plain, modulus := 11,
    valueKind := .remainder, map := [(10, .char '0')], mapWhen := [spMg] }

/-- voterId.R6: DV2 at position 12, weights 7, 8, 9 on the UF digits and DV1 as written. -/
def r6 : Desc :=
  { target := 12, inputs := [9, 10, 11], charValue := .digit,
    weights := [7, 8, 9], product := .plain, modulus := 11,
    valueKind := .remainder, map := [(10, .char '0')], mapWhen := [spMg] }

/-- voterId.R5, R6: the two check digit descriptors, in target order. -/
def checkDigits : List Desc := [r5, r6]

/-- The UF code at positions 9-10, as a number. -/
def ufCode (l : List Char) : Nat := charNum (charAt l 9) * 10 + charNum (charAt l 10)

/-- voterId.R4: UF codes 01 to 28. -/
def validUf (l : List Char) : Bool := decide (1 ≤ ufCode l ∧ ufCode l ≤ 28)

/-- voterId.R8: UF, then both check digits in the chosen mode. -/
def validDigits (m : Mode) (l : List Char) : Bool :=
  validUf l && allAccept checkDigits l m

/-- voterId.R1-R8: is `s` a valid voter ID in mode `m`? -/
def isValid (s : String) (m : Mode) : Bool :=
  match canonical s.toList with
  | some l => validDigits m l
  | none => false

/-- voterId.R12 -/
def parse (s : String) : Except Kind String :=
  match canonical s.toList with
  | some l => .ok (String.ofList l)
  | none => .error .invalidInput

/-- voterId.R10, R11: the UF of issue of a valid value (permissive mode). Shape is invalid_input,
then the UF code (invalid_input), then the check digits (invalid_check_digit). -/
def getInfo (s : String) : Except Kind String :=
  match canonical s.toList with
  | none => .error .invalidInput
  | some l =>
    match List.lookup (String.ofList [charAt l 9, charAt l 10]) Brasil.Generated.voterIdUfCodes with
    | none => .error .invalidInput
    | some uf => if validDigits .permissive l then .ok uf else .error .invalidCheckDigit

/-- voterId.R14. Deterministic: sequence 10234567, UF 03 (RJ), then the check digits. -/
def generateChars : List Char := fill checkDigits ("1023456703".toList ++ ['0', '0'])

/-- voterId.R14: the generated voter ID. -/
def generate : String := String.ofList generateChars

end Brasil.VoterId
