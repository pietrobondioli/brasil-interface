/-!
C-NORM steps shared by every identifier domain (conventions §5, contract-format §3).
Works on code points (`List Char`), so the 256 cap and the separators are exact.
-/

namespace Brasil

/-- Error kinds (C-ERR-1/2). The function name is added by the caller. -/
inductive Kind where
  /-- Wrong type, empty, or wrong shape after normalisation (`invalid_input`). -/
  | invalidInput
  /-- Shape is right, check digit is wrong (`invalid_check_digit`). -/
  | invalidCheckDigit
  /-- A parameter other than the value is wrong (`invalid_argument`). -/
  | invalidArgument
  /-- Well-formed input the library has no rule for, on purpose (`unsupported`). -/
  | unsupported
  /-- Numeric or date value outside the supported range (`out_of_range`). -/
  | outOfRange
  deriving DecidableEq, Repr

/-- The stable kind name used in the contract (`invalid_input`, ...). -/
def Kind.name : Kind → String
  | .invalidInput => "invalid_input"
  | .invalidCheckDigit => "invalid_check_digit"
  | .invalidArgument => "invalid_argument"
  | .unsupported => "unsupported"
  | .outOfRange => "out_of_range"

/-- C-NORM-8: input longer than this many code points is rejected before any other work. -/
def cap : Nat := 256

/-- ASCII digits only (C-NORM-4). -/
def isDigitChar (c : Char) : Bool := 48 ≤ c.toNat && c.toNat ≤ 57

/-- C-NORM-2: exactly the Unicode White_Space set, listed. No platform trim. -/
def isWhiteSpace (c : Char) : Bool :=
  let n := c.toNat
  (9 ≤ n && n ≤ 13) || n == 0x20 || n == 0x85 || n == 0xA0 || n == 0x1680 ||
    (0x2000 ≤ n && n ≤ 0x200A) || n == 0x2028 || n == 0x2029 || n == 0x202F ||
    n == 0x205F || n == 0x3000

/-- Drop the White_Space characters at both ends (C-NORM-2). -/
def trimChars (cs : List Char) : List Char :=
  ((cs.dropWhile isWhiteSpace).reverse.dropWhile isWhiteSpace).reverse

/-- C-NORM-5: upper-case ASCII a-z, nothing else. -/
def asciiUpper (c : Char) : Char :=
  if 97 ≤ c.toNat && c.toNat ≤ 122 then Char.ofNat (c.toNat - 32) else c

/-- C-NORM-2, 3, 5: trim, drop the separators anywhere, then fold case if `upper`. -/
def clean (seps : List Char) (upper : Bool) (cs : List Char) : List Char :=
  let s := (trimChars cs).filter (fun c => !seps.contains c)
  if upper then s.map asciiUpper else s

/-- `ok i c` holds for every character, `i` being its 1-based position counted from `i0`. -/
def allPos (ok : Nat → Char → Bool) : Nat → List Char → Bool
  | _, [] => true
  | i, c :: cs => ok i c && allPos ok (i + 1) cs

/-- C-NORM-1..8 for one domain: the canonical characters, or `none` (invalid_input).
`ok i c` checks the 1-based position `i`; `lengths` lists the allowed canonical lengths. -/
def canonical (seps : List Char) (upper : Bool) (lengths : List Nat)
    (ok : Nat → Char → Bool) (cs : List Char) : Option (List Char) :=
  if cap < cs.length then none
  else
    let s := clean seps upper cs
    if lengths.contains s.length && allPos ok 1 s then some s else none

/-- All characters equal (the rejectAllSame rules: cpf.R5, cnh.R6, pis.R6). -/
def allSame : List Char → Bool
  | [] => true
  | c :: cs => cs.all (· == c)

/-- Shape mask (contract §3): `d` takes the next canonical character, anything else is literal. -/
def applyMask : List Char → List Char → List Char
  | [], _ => []
  | 'd' :: m, c :: cs => c :: applyMask m cs
  | 'd' :: m, [] => applyMask m []
  | ch :: m, cs => ch :: applyMask m cs

/-- Apply a shape mask to canonical characters (contract §3). -/
def maskChars (mask : String) (l : List Char) : String :=
  String.ofList (applyMask mask.toList l)

end Brasil
