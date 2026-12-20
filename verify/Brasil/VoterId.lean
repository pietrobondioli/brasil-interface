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

def checkDigits : List Desc := [r5, r6]

/-- The UF code at positions 9-10, as a number. -/
def ufCode (l : List Char) : Nat := charNum (charAt l 9) * 10 + charNum (charAt l 10)

/-- voterId.R4: UF codes 01 to 28. -/
def validUf (l : List Char) : Bool := decide (1 ≤ ufCode l ∧ ufCode l ≤ 28)

/-- voterId.R8: UF, then both check digits in the chosen mode. -/
def validDigits (m : Mode) (l : List Char) : Bool :=
  validUf l && allAccept checkDigits l m

def isValid (s : String) (m : Mode) : Bool :=
  match canonical s.toList with
  | some l => validDigits m l
  | none => false

/-- voterId.R13: no display mask is sourced (DEC-43). -/
def format (_s : String) : Except Kind String := .error .unsupported

/-- voterId.R12 -/
def parse (s : String) : Except Kind String :=
  match canonical s.toList with
  | some l => .ok (String.ofList l)
  | none => .error .invalidInput

/-- voterId.R14. Deterministic: sequence 10234567, UF 03 (RJ), then the check digits. -/
def generateChars : List Char := fill checkDigits ("1023456703".toList ++ ['0', '0'])

def generate : String := String.ofList generateChars

/-- voterId.R3, in code order 01 to 28. -/
def ufTable : List String :=
  ["SP", "MG", "RJ", "RS", "BA", "PR", "CE", "PE", "SC", "GO", "MA", "PB", "PA", "ES",
   "PI", "RN", "AL", "MT", "MS", "DF", "SE", "AM", "RO", "AC", "AP", "RR", "TO", "Exterior"]

structure Info where
  uf : String

/-- voterId.R10, R11. The check digits are read in permissive mode (the default). -/
def getInfo (s : String) : Except Kind Info :=
  match canonical s.toList with
  | some l =>
    if !validUf l then .error .invalidInput
    else if validDigits .permissive l then .ok { uf := ufTable.getD (ufCode l - 1) "" }
    else .error .invalidCheckDigit
  | none => .error .invalidInput

end Brasil.VoterId
