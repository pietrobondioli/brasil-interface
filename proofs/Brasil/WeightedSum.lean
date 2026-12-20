import Brasil.Normalise

/-!
The generic weighted-sum check digit (contract-format §4.1, design gap G4).
One structure mirrors the JSON descriptor field for field, so `oracle describe`
can print it and CI can diff it against `contract.json`.
-/

namespace Brasil.WeightedSum

/-- How a canonical character becomes a number (`charValue`). -/
inductive CharValue where
  /-- `0`-`9` read as their digit value. -/
  | digit
  /-- ASCII code minus 48: digits as above, `A`=17 .. `Z`=42 (CNPJ alphanumeric). -/
  | asciiMinus48
  deriving DecidableEq, Repr

/-- What is done to each product `x * w` before summing (`productTransform`). -/
inductive Product where
  /-- Keep the product as it is. -/
  | plain
  /-- Replace the product by the sum of its decimal digits. -/
  | digitSum
  deriving DecidableEq, Repr

/-- How the sum `s` becomes the value `v` (`value`). -/
inductive ValueKind where
  /-- `s mod m`, so `0` .. `m-1`. -/
  | remainder
  /-- `m - (s mod m)`, so `1` .. `m`. -/
  | complement
  /-- `(m - (s mod m)) mod m`, so `0` .. `m-1`. -/
  | complementMod
  /-- `(s * 10) mod m`, so `0` .. `m-1`. -/
  | times10Remainder
  deriving DecidableEq, Repr

/-- C-MODE-1: validation mode. Generators always use `strict`. -/
inductive Mode where
  /-- Validation accepts every char an entry allows, the permissive set included. -/
  | permissive
  /-- Validation accepts only the strict char. Generators always use this. -/
  | strict
  deriving DecidableEq, Repr

/-- A map entry: one char, a list of accepted chars, or strict/permissive sets. -/
inductive Accept where
  /-- One char, accepted in every mode. -/
  | char (c : Char)
  /-- A list of chars, accepted in every mode; a generator writes the first. -/
  | list (cs : List Char)
  /-- A strict char and a permissive set (C-MODE-1). -/
  | modes (strict : Char) (permissive : List Char)
  deriving Repr

/-- The chars an entry accepts in the given mode. -/
def Accept.of : Mode → Accept → List Char
  | .strict, .char c => [c]
  | .permissive, .char c => [c]
  | _, .list cs => cs
  | .strict, .modes s _ => [s]
  | .permissive, .modes _ p => p

/-- `mapWhen`: when the characters at `positions` spell one of `values`, use `map` first. -/
structure Cond where
  /-- 1-based positions whose characters are joined into one string. -/
  positions : List Nat
  /-- The condition holds when that string is one of these. -/
  values : List String

/-- One `mapWhen` entry: when `cond` holds, `map` replaces the default map. -/
structure Rule where
  /-- When the rule applies. -/
  cond : Cond
  /-- The overriding map, from value to accepted chars. -/
  map : List (Nat × Accept)

/-- Positions are 1-based. `weights` is aligned with `inputs`. -/
structure Desc where
  /-- The 1-based position of the check character this descriptor produces. -/
  target : Nat
  /-- The 1-based positions summed. -/
  inputs : List Nat
  /-- How each input character becomes a number. -/
  charValue : CharValue
  /-- One weight per input, in the same order. -/
  weights : List Nat
  /-- Transform applied to each product before the sum. -/
  product : Product
  /-- The modulus `m`. -/
  modulus : Nat
  /-- How the sum becomes the value `v`. -/
  valueKind : ValueKind
  /-- Default map from value to accepted check chars. -/
  map : List (Nat × Accept) := []
  /-- Conditional overrides of `map`, checked in order. -/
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

/-- The weighted sum `s` over the inputs, each product digit-summed if `product` says so. -/
def weightedSum (d : Desc) (l : List Char) : Nat :=
  ((d.inputs.zip d.weights).map fun (p, w) =>
    match d.product with
    | .plain => charNum (charAt l p) * w
    | .digitSum => digitSum (charNum (charAt l p) * w)).sum

/-- The value `v` for the weighted sum `s` under modulus `m` (contract §4.1). -/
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

/-- The chars accepted at the target for this descriptor's sum, in the given mode. -/
def accepted (d : Desc) (l : List Char) (m : Mode) : List Char :=
  acceptedOf (entries d l) (valueOf d.valueKind (weightedSum d l) d.modulus) m

/-- Does the character at the target belong to the accepted set? -/
def accepts (d : Desc) (l : List Char) (m : Mode) : Bool :=
  (accepted d l m).contains (charAt l d.target)

/-- The check character a generator writes at `d.target` (strict entry, C-MODE-3). -/
def gen (d : Desc) (l : List Char) : Char :=
  (accepted d l .strict).headD '0'

/-- Writes the check characters in target order. `ds` must be sorted by target. -/
def fill (ds : List Desc) (l : List Char) : List Char :=
  ds.foldl (fun acc d => acc.set (d.target - 1) (gen d acc)) l

/-- Every descriptor's target is accepted. -/
def allAccept (ds : List Desc) (l : List Char) (m : Mode) : Bool :=
  ds.all fun d => accepts d l m

end Brasil.WeightedSum
