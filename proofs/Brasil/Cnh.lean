import Brasil.Normalise

/-!
CNH (cnh.R1-R11, spec/domains/cnh/rules.en.md).
The check digits are a custom descriptor (contract-format 4.3): DV2 depends on the `dsc`
step of DV1 (cnh.R4, R5), which the weighted-sum form cannot express. This file is the
executable meaning of `Brasil.Cnh.checkDigits`.
-/

namespace Brasil.Cnh

open Brasil

/-- cnh.R1-R3: 11 ASCII digits after removing the ASCII space. -/
def canonical (cs : List Char) : Option (List Char) :=
  Brasil.canonical [' '] false [11] (fun _ c => isDigitChar c) cs

/-- The weighted sum of the base digits with the given weights. -/
def weighted (ws : List Nat) (base : List Nat) : Nat :=
  ((ws.zip base).map fun (w, d) => w * d).sum

/-- cnh.R4, R5: (DV1, DV2) for the 9 base digits (positions 1-9, values 0-9).
DV1 uses weights 9..1; DV2 uses weights 1..9 and subtracts `dsc` (2 when r1 = 10). -/
def checkDigits (base : List Nat) : Nat × Nat :=
  let r1 := weighted [9, 8, 7, 6, 5, 4, 3, 2, 1] base % 11
  let dsc := if r1 = 10 then 2 else 0
  let dv1 := if r1 = 10 then 0 else r1
  let r2 := weighted [1, 2, 3, 4, 5, 6, 7, 8, 9] base % 11
  let x2 := if r2 < dsc then r2 + 11 - dsc else r2 - dsc
  (dv1, if 10 ≤ x2 then 0 else x2)

/-- The digit value of an ASCII digit character. -/
def digitValue (c : Char) : Nat := c.toNat - 48

/-- The ASCII digit character for `n`. -/
def digitChar (n : Nat) : Char := Char.ofNat (48 + n)

/-- cnh.R4-R7 on canonical digits. -/
def validDigits (l : List Char) : Bool :=
  let (dv1, dv2) := checkDigits ((l.take 9).map digitValue)
  !allSame l && l.getD 9 default == digitChar dv1 && l.getD 10 default == digitChar dv2

/-- cnh.R1-R11: is `s` a valid CNH number? Any other string is `false`. -/
def isValid (s : String) : Bool :=
  match canonical s.toList with
  | some l => validDigits l
  | none => false

/-- cnh.R10 -/
def parse (s : String) : Except Kind String :=
  match canonical s.toList with
  | some l => .ok (String.ofList l)
  | none => .error .invalidInput

/-- cnh.R11. Deterministic: the base 012345678 with its check digits. -/
def generate : String :=
  let base := [0, 1, 2, 3, 4, 5, 6, 7, 8]
  let (dv1, dv2) := checkDigits base
  String.ofList ("012345678".toList ++ [digitChar dv1, digitChar dv2])

end Brasil.Cnh
