import Brasil.Normalise

/-!
The generic weighted-sum check digit (contract-format §4.1, design gap G4).
One structure mirrors the JSON descriptor field for field, so `oracle describe`
can print it and CI can diff it against `contract.json`.
-/

namespace Brasil.WeightedSum

inductive CharValue where
  | digit
  | asciiMinus48
  deriving DecidableEq, Repr

inductive Product where
  | plain
  | digitSum
  deriving DecidableEq, Repr

inductive ValueKind where
  | remainder
  | complement
  | complementMod
  | times10Remainder
  deriving DecidableEq, Repr

/-- C-MODE-1: validation mode. Generators always use `strict`. -/
inductive Mode where
  | permissive
  | strict
  deriving DecidableEq, Repr

/-- A map entry: one char, a list of accepted chars, or strict/permissive sets. -/
inductive Accept where
  | char (c : Char)
  | list (cs : List Char)
  | modes (strict : Char) (permissive : List Char)
  deriving Repr

def Accept.of : Mode → Accept → List Char
  | .strict, .char c => [c]
  | .permissive, .char c => [c]
  | _, .list cs => cs
  | .strict, .modes s _ => [s]
  | .permissive, .modes _ p => p

/-- `mapWhen`: when the characters at `positions` spell one of `values`, use `map` first. -/
structure Cond where
  positions : List Nat
  values : List String

structure Rule where
  cond : Cond
  map : List (Nat × Accept)

/-- Positions are 1-based. `weights` is aligned with `inputs`. -/
structure Desc where
  target : Nat
  inputs : List Nat
  charValue : CharValue
  weights : List Nat
  product : Product
  modulus : Nat
  valueKind : ValueKind
  map : List (Nat × Accept) := []
  mapWhen : List Rule := []

/-- The 1-based character at `p`. Only called with positions the normaliser has checked. -/
def charAt (l : List Char) (p : Nat) : Char := l.getD (p - 1) default

/-- Digits are 0-9; ascii-minus-48 gives the same for digits and 17..42 for A..Z. -/
def charNum (c : Char) : Nat := c.toNat - 48

/-- Sum of the decimal digits (productTransform `digit-sum`). -/
def digitSum (n : Nat) : Nat :=
  if h : n < 10 then n else n % 10 + digitSum (n / 10)
termination_by n
decreasing_by omega

def weightedSum (d : Desc) (l : List Char) : Nat :=
  ((d.inputs.zip d.weights).map fun (p, w) =>
    match d.product with
    | .plain => charNum (charAt l p) * w
    | .digitSum => digitSum (charNum (charAt l p) * w)).sum

def valueOf (k : ValueKind) (s m : Nat) : Nat :=
  match k with
  | .remainder => s % m
  | .complement => m - s % m
  | .complementMod => (m - s % m) % m
  | .times10Remainder => (s * 10) % m

/-- Entries in lookup order: the first matching `mapWhen` override, then `map`. -/
def entries (d : Desc) (l : List Char) : List (Nat × Accept) :=
  let hit := d.mapWhen.find? fun r => r.cond.values.contains (String.ofList (r.cond.positions.map (charAt l)))
  (hit.map (·.map)).getD [] ++ d.map

/-- Accepted chars for remainder `v`. An absent entry is the decimal string of `v`:
one char below 10, nothing otherwise (the lint makes sure this never decides a value). -/
def acceptedOf (table : List (Nat × Accept)) (v : Nat) (m : Mode) : List Char :=
  match table.find? (fun e => e.1 == v) with
  | some (_, a) => a.of m
  | none => if v < 10 then [Char.ofNat (48 + v)] else []

def accepted (d : Desc) (l : List Char) (m : Mode) : List Char :=
  acceptedOf (entries d l) (valueOf d.valueKind (weightedSum d l) d.modulus) m

def accepts (d : Desc) (l : List Char) (m : Mode) : Bool :=
  (accepted d l m).contains (charAt l d.target)

/-- The check character a generator writes at `d.target` (strict entry, C-MODE-3). -/
def gen (d : Desc) (l : List Char) : Char :=
  (accepted d l .strict).headD '0'

/-- Writes the check characters in target order. `ds` must be sorted by target. -/
def fill (ds : List Desc) (l : List Char) : List Char :=
  ds.foldl (fun acc d => acc.set (d.target - 1) (gen d acc)) l

def allAccept (ds : List Desc) (l : List Char) (m : Mode) : Bool :=
  ds.all fun d => accepts d l m

end Brasil.WeightedSum
