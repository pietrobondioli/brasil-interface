import Brasil.Generated.Data
import Brasil.Normalise
import Brasil.WeightedSum

/-!
CPF (cpf.R1-R11, spec/domains/cpf/rules.en.md). The check digits are the generic
weighted-sum descriptors; R5 (all-same) is its own predicate, as the contract says.
-/

namespace Brasil.Cpf

open Brasil Brasil.WeightedSum

/-- cpf.R1, R2: 11 ASCII digits after the separators `.`, `-` and space are removed. -/
def canonical (cs : List Char) : Option (List Char) :=
  Brasil.canonical [' ', '.', '-'] false [11] (fun _ c => isDigitChar c) cs

/-- cpf.R3: DV1 at position 10, weights 10..2 on positions 1-9. -/
def r3 : Desc :=
  { target := 10, inputs := [1, 2, 3, 4, 5, 6, 7, 8, 9], charValue := .digit,
    weights := [10, 9, 8, 7, 6, 5, 4, 3, 2], product := .plain, modulus := 11,
    valueKind := .complement, map := [(10, .char '0'), (11, .char '0')] }

/-- cpf.R4: DV2 at position 11, weights 11..2 on positions 1-10 (DV1 included). -/
def r4 : Desc :=
  { target := 11, inputs := [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], charValue := .digit,
    weights := [11, 10, 9, 8, 7, 6, 5, 4, 3, 2], product := .plain, modulus := 11,
    valueKind := .complement, map := [(10, .char '0'), (11, .char '0')] }

/-- cpf.R3, R4: the two check digit descriptors, in target order. -/
def checkDigits : List Desc := [r3, r4]

/-- cpf.R3, R4, R5 on canonical digits (R5 is `allSame`, shared with CNH). -/
def validDigits (l : List Char) : Bool :=
  !allSame l && allAccept checkDigits l .permissive

/-- cpf.R1-R5: is `s` a valid CPF? -/
def isValid (s : String) : Bool :=
  match canonical s.toList with
  | some l => validDigits l
  | none => false

/-- cpf.R7, R8: `000.000.000-00`, or `***.ddd.ddd-**` when obfuscated. -/
def format (s : String) (obfuscate : Bool) : Except Kind String :=
  match canonical s.toList with
  | none => .error .invalidInput
  | some l =>
    if obfuscate then .ok (String.ofList (applyMask "***.ddd.ddd-**".toList (l.drop 3)))
    else .ok (maskChars "ddd.ddd.ddd-dd" l)

/-- cpf.R9 -/
def parse (s : String) : Except Kind String :=
  match canonical s.toList with
  | some l => .ok (String.ofList l)
  | none => .error .invalidInput

/-- The check digits of a 9-digit base (cpf.R3, R4). -/
def dv1 (base : List Char) : Char := gen r3 (base ++ ['0', '0'])

/-- cpf.R4: DV2 for a 9-digit base, with DV1 written in at position 10. -/
def dv2 (base : List Char) : Char := gen r4 (base ++ [dv1 base, '0'])

/-- cpf.R10. Deterministic: the base 012345678 with its check digits. The oracle needs
no randomness; the property (valid, not all-same) holds for this draw. -/
def generateChars : List Char := fill checkDigits ("012345678".toList ++ ['0', '0'])

/-- cpf.R10: the generated CPF, with the `ddd.ddd.ddd-dd` mask when `formatted`. -/
def generate (formatted : Bool) : String :=
  if formatted then maskChars "ddd.ddd.ddd-dd" generateChars else String.ofList generateChars

/-- The fiscal region and states of a valid CPF (cpf.R6). -/
structure Info where
  /-- The fiscal region, digit 9 of the CPF. -/
  fiscalRegion : String
  /-- The states of that fiscal region, from the generated table. -/
  states : List String

/-- cpf.R6: the fiscal region of a valid CPF (digit 9) and its states from the generated
`cpfRegions` table. Invalid shape and all-same are invalid_input; wrong check digits are
invalid_check_digit. -/
def getInfo (s : String) : Except Kind Info :=
  match canonical s.toList with
  | none => .error .invalidInput
  | some l =>
    if allSame l then .error .invalidInput
    else if validDigits l then
      let r := String.singleton (charAt l 9)
      .ok { fiscalRegion := r, states := (Brasil.Generated.cpfRegions.lookup r).getD [] }
    else .error .invalidCheckDigit

end Brasil.Cpf
