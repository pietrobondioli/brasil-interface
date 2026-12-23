import Brasil.Normalise
import Brasil.WeightedSum

/-!
CNPJ, numeric and alphanumeric (cnpj.R1-R12, spec/domains/cnpj/rules.en.md).
Positions 1-12 are `0-9A-Z`, positions 13-14 are digits. Character value of a letter is its
ASCII code minus 48 (A = 17 ... Z = 42).
-/

namespace Brasil.Cnpj

open Brasil Brasil.WeightedSum

/-- cnpj.R1, R2, R3: `0-9A-Z` at 1-12, digits at 13-14, lower case folded first. -/
def canonical (cs : List Char) : Option (List Char) :=
  Brasil.canonical [' ', '.', '/', '-'] true [14]
    (fun i c => if i ≤ 12 then isDigitChar c || (65 ≤ c.toNat && c.toNat ≤ 90) else isDigitChar c) cs

/-- cnpj.R5: DV1 at position 13, weights 5,4,3,2,9,8,7,6,5,4,3,2. -/
def r5 : Desc :=
  { target := 13, inputs := [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], charValue := .asciiMinus48,
    weights := [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2], product := .plain, modulus := 11,
    valueKind := .complement, map := [(10, .char '0'), (11, .char '0')] }

/-- cnpj.R6: DV2 at position 14, weights 6,5,4,3,2,9,8,7,6,5,4,3,2 (DV1 included). -/
def r6 : Desc :=
  { target := 14, inputs := [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13], charValue := .asciiMinus48,
    weights := [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2], product := .plain, modulus := 11,
    valueKind := .complement, map := [(10, .char '0'), (11, .char '0')] }

/-- cnpj.R5, R6: the two check digit descriptors, in target order. -/
def checkDigits : List Desc := [r5, r6]

/-- The two check digits match the base, in permissive mode. -/
def validDigits (l : List Char) : Bool :=
  allAccept checkDigits l .permissive

/-- Is `s` a valid CNPJ, numeric or alphanumeric? -/
def isValid (s : String) : Bool :=
  match canonical s.toList with
  | some l => validDigits l
  | none => false

/-- cnpj.R9 -/
def format (s : String) : Except Kind String :=
  match canonical s.toList with
  | some l => .ok (maskChars "dd.ddd.ddd/dddd-dd" l)
  | none => .error .invalidInput

/-- cnpj.R10 -/
def parse (s : String) : Except Kind String :=
  match canonical s.toList with
  | some l => .ok (String.ofList l)
  | none => .error .invalidInput

/-- cnpj.R12: the root (1-8), branch (9-12) and check digits (13-14) of a valid CNPJ. A shape
failure is invalid_input; a wrong check digit is invalid_check_digit (C-SIG-6). -/
structure Info where
  /-- Positions 1-8. -/
  root : String
  /-- Positions 9-12. -/
  branch : String
  /-- Positions 13-14. -/
  checkDigits : String

/-- cnpj.R12: the parts of a valid CNPJ, from the canonical form. -/
def getInfo (s : String) : Except Kind Info :=
  match canonical s.toList with
  | none => .error .invalidInput
  | some l =>
    if validDigits l then
      .ok { root := String.ofList (l.take 8), branch := String.ofList ((l.drop 8).take 4),
            checkDigits := String.ofList (l.drop 12) }
    else .error .invalidCheckDigit

/-- cnpj.R11. Deterministic: the base 12ABC34501DE with its check digits. -/
def generateChars : List Char := fill checkDigits ("12ABC34501DE".toList ++ ['0', '0'])

/-- cnpj.R11: the generated CNPJ, with the `dd.ddd.ddd/dddd-dd` mask when `formatted`. -/
def generate (formatted : Bool) : String :=
  if formatted then maskChars "dd.ddd.ddd/dddd-dd" generateChars else String.ofList generateChars

end Brasil.Cnpj
